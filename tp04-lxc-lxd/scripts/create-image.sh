#!/usr/bin/env bash
# Prépare un modèle Ubuntu générique (sans secret ni identifiant d'instance)
# et le publie comme image LXD.
# Usage : scripts/create-image.sh   (variables : BASE, TEMPLATE, ALIAS)
set -euo pipefail

BASE="${BASE:-ubuntu:24.04}"
TEMPLATE="${TEMPLATE:-ct-template}"
ALIAS="${ALIAS:-bd2c-ubuntu}"

if lxc image info "$ALIAS" >/dev/null 2>&1; then
  echo "L'image $ALIAS existe déjà : rien à faire"
  exit 0
fi

if ! lxc info "$TEMPLATE" >/dev/null 2>&1; then
  lxc launch "$BASE" "$TEMPLATE"
fi
lxc start "$TEMPLATE" 2>/dev/null || true
lxc exec "$TEMPLATE" -- cloud-init status --wait

# Paquets communs
lxc exec "$TEMPLATE" -- bash -c 'export DEBIAN_FRONTEND=noninteractive; apt-get update -qq && apt-get install -y -qq python3 openssh-server curl git vim'

# Nettoyage : caches, historiques, identifiant machine, état cloud-init, clés d'hôte SSH, journaux
lxc exec "$TEMPLATE" -- bash -c '
  apt-get clean
  rm -rf /var/lib/apt/lists/*
  cloud-init clean --logs
  truncate -s 0 /etc/machine-id
  rm -f /etc/ssh/ssh_host_*
  rm -f /root/.bash_history /home/*/.bash_history
  rm -rf /tmp/* /var/tmp/*
  find /var/log -type f -name "*.log" -exec truncate -s 0 {} \;
'

lxc stop "$TEMPLATE"
lxc publish "$TEMPLATE" --alias "$ALIAS"
lxc image list
