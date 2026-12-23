#!/usr/bin/env python3
"""Déploie des conteneurs LXD décrits dans un fichier YAML.

Étapes : lecture, validation, création (cloud-init via Jinja2), attente,
collecte des IP, génération d'un inventaire Ansible par rôle.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parent.parent
ROLE_GROUPS = {
    "ubuntu": "ubuntu",
    "nginx": "webservers",
    "postgresql": "dbservers",
    "minio": "objectstorage",
}
PROFILES = {"small", "medium", "large"}
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
REQUIRED = ("name", "image", "profile", "role")


class DeployError(Exception):
    """Erreur d'exécution (commande lxc, délai dépassé, fichier manquant)."""


def lxc(*args, stdin=None, timeout=900):
    """Exécute une commande lxc (check=True) et renvoie sa sortie standard."""
    try:
        result = subprocess.run(
            ["lxc", *args], check=True, text=True,
            capture_output=True, input=stdin, timeout=timeout,
        )
    except subprocess.CalledProcessError as exc:
        raise DeployError(f"lxc {' '.join(args)} a échoué : {exc.stderr.strip()}") from exc
    except subprocess.TimeoutExpired as exc:
        raise DeployError(f"lxc {' '.join(args)} : délai dépassé") from exc
    return result.stdout


def load_config(path):
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise DeployError(f"lecture de {path} impossible : {exc}") from exc
    if not isinstance(data, dict) or "containers" not in data:
        raise DeployError(f"{path} : clé 'containers' absente")
    return data["containers"]


def validate(items):
    """Renvoie la liste des erreurs de validation (vide si la demande est valide)."""
    if not isinstance(items, list) or not items:
        return ["'containers' doit être une liste non vide"]
    errors, seen = [], set()
    for i, c in enumerate(items, 1):
        if not isinstance(c, dict):
            errors.append(f"entrée {i} : doit être un dictionnaire")
            continue
        missing = [k for k in REQUIRED if not c.get(k)]
        if missing:
            errors.append(f"entrée {i} : champs manquants {missing}")
            continue
        name = c["name"]
        if not isinstance(name, str) or not NAME_RE.match(name):
            errors.append(f"entrée {i} : nom invalide {name!r} (minuscules, chiffres, tirets)")
        elif name in seen:
            errors.append(f"{name} : nom en double")
        else:
            seen.add(name)
        if c["profile"] not in PROFILES:
            errors.append(f"{name} : profil inconnu {c['profile']!r} (autorisés : {sorted(PROFILES)})")
        if c["role"] not in ROLE_GROUPS:
            errors.append(f"{name} : rôle inconnu {c['role']!r} (autorisés : {sorted(ROLE_GROUPS)})")
        if not isinstance(c["image"], str):
            errors.append(f"{name} : image doit être une chaîne")
    return errors


def existing_instances():
    return {i["name"]: i for i in json.loads(lxc("list", "--format=json"))}


def known_profiles():
    lines = lxc("profile", "list", "--format=csv").splitlines()
    return {line.split(",")[0] for line in lines if line}


def render_user_data(public_key):
    env = Environment(
        loader=FileSystemLoader(ROOT / "cloud-init" / "templates"),
        undefined=StrictUndefined,
    )
    return env.get_template("user-data.yml.j2").render(ssh_public_key=public_key)


def create(container, public_key):
    name = container["name"]
    lxc("init", container["image"], name, "-p", "default", "-p", container["profile"])
    lxc("config", "set", name, "cloud-init.user-data", "-", stdin=render_user_data(public_key))
    lxc("start", name)


def wait_cloud_init(name):
    lxc("exec", name, "--", "cloud-init", "status", "--wait", timeout=600)


def ipv4(instance):
    state = instance.get("state") or {}
    for addr in state.get("network", {}).get("eth0", {}).get("addresses", []):
        if addr["family"] == "inet" and addr["scope"] == "global":
            return addr["address"]
    return None


def collect_ips(names, wait=90):
    ips, deadline = {}, time.time() + wait
    while time.time() < deadline:
        instances = existing_instances()
        ips = {n: ipv4(instances[n]) for n in names if n in instances}
        if all(ips.get(n) for n in names):
            return ips
        time.sleep(3)
    missing = [n for n in names if not ips.get(n)]
    raise DeployError(f"pas d'adresse IP pour : {missing}")


def write_inventory(path, containers, ips):
    children = {}
    for c in containers:
        group = ROLE_GROUPS[c["role"]]
        host = {"ansible_host": ips[c["name"]]}
        children.setdefault(group, {"hosts": {}})["hosts"][c["name"]] = host
    inventory = {"all": {"vars": {"ansible_user": "clouduser"}, "children": children}}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Généré par scripts/deploy-containers.py : ne pas modifier à la main\n"
        + yaml.safe_dump(inventory, sort_keys=False),
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(ROOT / "config" / "containers.yml"))
    parser.add_argument("--inventory", default=str(ROOT / "inventory" / "hosts.yml"))
    parser.add_argument(
        "--key", default=str(Path.home() / ".ssh" / "bd2c_tp2.pub"),
        help="clé publique SSH injectée par cloud-init",
    )
    args = parser.parse_args()

    try:
        containers = load_config(args.config)
        errors = validate(containers)
        if errors:
            print("Demande invalide, rien n'a été créé :", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            return 2

        absent = {c["profile"] for c in containers} - known_profiles()
        if absent:
            print(f"Profils absents de LXD : {sorted(absent)}", file=sys.stderr)
            return 2
        try:
            public_key = Path(args.key).read_text(encoding="utf-8").strip()
        except OSError as exc:
            raise DeployError(f"clé publique illisible : {exc}") from exc

        existing = existing_instances()
        created = []
        for c in containers:
            name = c["name"]
            if name in existing:
                print(f"{name} : déjà présent, ignoré")
                if existing[name].get("status") != "Running":
                    lxc("start", name)
                continue
            print(f"{name} : création ({c['image']}, profil {c['profile']})")
            create(c, public_key)
            created.append(name)
        for name in created:
            wait_cloud_init(name)
            print(f"{name} : cloud-init terminé")

        ips = collect_ips([c["name"] for c in containers])
        write_inventory(args.inventory, containers, ips)
    except DeployError as exc:
        print(f"ERREUR : {exc}", file=sys.stderr)
        return 1

    print(f"\n{'NOM':<12}{'RÔLE':<12}IP")
    for c in containers:
        print(f"{c['name']:<12}{c['role']:<12}{ips[c['name']]}")
    print(f"\nInventaire écrit : {args.inventory}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
