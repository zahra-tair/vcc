#!/usr/bin/env bash
# Crée un conteneur LXD s'il n'existe pas, puis attend son adresse IP.
# Usage : scripts/create-container.sh <nom> [image]
set -euo pipefail

NAME="${1:?Usage: $0 <nom> [image]}"
IMAGE="${2:-ubuntu:24.04}"

if lxc info "$NAME" >/dev/null 2>&1; then
  echo "$NAME existe déjà : rien à faire"
  exit 0
fi

lxc launch "$IMAGE" "$NAME"

ip=""
for _ in $(seq 1 30); do
  ip=$(lxc list "$NAME" -c 4 --format csv | cut -d' ' -f1)
  [ -n "$ip" ] && break
  sleep 2
done

if [ -z "$ip" ]; then
  echo "ERREUR : $NAME n'a pas obtenu d'adresse IP (voir lxc info $NAME)" >&2
  exit 1
fi
echo "$NAME prêt : $ip"
