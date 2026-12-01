# TP3 : Ansible

## Environnement

- Contrôleur : Ubuntu 24.04, Ansible core 2.16.3
- Cibles (VM du TP2, Ubuntu 24.04) : web01 (192.168.122.101), db01 (192.168.122.102), s301 (192.168.122.103, VM admin01 du TP2)
- Connexion : utilisateur etudiant, clé SSH, sudo sans mot de passe

Écarts avec l'énoncé :

- Ubuntu sur toutes les VM (pas de Rocky) : les tâches de la famille RedHat seront ignorées (skipped).
- Utilisateur etudiant (créé par cloud-init au TP2) à la place de clouduser.
- Adresses IP fixes obtenues par réservation DHCP dans le réseau libvirt default (une réservation par adresse MAC).

Aucun secret n'est versionné (mots de passe Vault, clés privées).

## Exercice 1 : architecture et connexion

Vérification sur chacune des 3 VM : cloud-init status = done, Python 3.12.3, sudo sans mot de passe OK.

Ansible n'a pas d'agent : il n'y a rien à installer sur les cibles. SSH transporte les opérations,
et Python, déjà présent sur la cible, exécute les modules.

## Exercice 2 : inventaires

Fichiers : inventory/hosts.ini, inventory/hosts.yml, ansible.cfg.
Groupes : webservers (web01), dbservers (db01), objectstorage (s301), et un groupe ajouté, fsaccloud, qui les regroupe.

Commandes : ansible-inventory --graph, ansible-inventory --list, ansible all --list-hosts, ansible all -m ping (pong sur les 3 cibles).

Comparaison INI / YAML : même résultat (mêmes hôtes, mêmes groupes). Le YAML décrit explicitement la hiérarchie,
l'INI est plus court pour un petit inventaire.

Le ping Ansible n'utilise pas ICMP : il se connecte en SSH, exécute un module Python et répond pong.
Un hôte est une machine ; un groupe est un ensemble d'hôtes servant à les cibler et à leur appliquer des variables communes.

## Exercice 3 : commandes ad hoc

Commandes exécutées sur les 3 VM :

    ansible all -m ping
    ansible all -m command -a "hostname"
    ansible all -m command -a "uptime"
    ansible all -m command -a "df -h"
    ansible all -m setup
    ansible all -m package -a "name=git state=present" -b
    ansible all -m file -a "path=/opt/bd2c state=directory mode=0755" -b

Travail en autonomie : mémoire (961 Mo par VM) et distribution (Ubuntu) affichées avec le module setup ;
installation de curl (package), création de /opt/fsaccloud (file), de l'utilisateur etudiant (user)
et copie d'un fichier local (copy).

Idempotence : à la deuxième exécution, package, file, user et copy retournent changed=false.

Différences entre modules :

- command : exécute une commande directement, sans shell : les pipes, redirections, && et ; ne fonctionnent pas
  (ils sont passés comme du texte). Il signale toujours changed, il n'est pas idempotent.
  Test : command avec echo a | tr a b affiche "a | tr a b".
- shell : exécute la commande via /bin/sh : pipes, redirections et enchaînements fonctionnent. Test : le même
  echo a | tr a b affiche b.
- package : installe ou vérifie un paquet avec le gestionnaire de paquets ; idempotent.
- file : gère l'état d'un fichier ou répertoire (existence, droits, propriétaire) ; idempotent.
- copy : dépose un fichier local sur la cible, seulement s'il est différent ; idempotent.
