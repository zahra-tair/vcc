# Exercice 6 : profils de ressources

Profils exportés avec `lxc profile show` : `small.yml`, `medium.yml`, `large.yml`.
Chaque profil de taille ne définit que les limites ; le réseau (`eth0` sur `lxdbr0`) et le disque racine (pool `default`)
viennent du profil `default` : `lxc launch ubuntu:24.04 <nom> -p default -p <taille>`.

| Profil | limits.cpu | limits.memory |
|---|---|---|
| small | 1 | 1GiB |
| medium | 2 | 2GiB |
| large | 4 | 4GiB |

## Contrôles

**6.1 Paramètres de default et de medium.** Dans `lxc config show ct-medium --expanded` : `default` apporte la carte réseau
`eth0` (réseau `lxdbr0`) et le disque `root` (pool `default`) ; `medium` apporte `limits.cpu: "2"` et `limits.memory: 2GiB`.
La liste des profils de l'instance est `default`, `medium`.

**6.2 Comparaison des instances.** Limites effectives mesurées dans les conteneurs :

| Instance | nproc | memory.max (octets) |
|---|---|---|
| ct-small | 1 | 1073741824 |
| ct-medium | 2 | 2147483648 |
| ct-large | 4 | 4294967296 |

**6.3 Deux profils qui définissent limits.memory.** Sur une instance de test, avec les profils `default,small,large` la limite
effective est 4GiB ; avec `default,large,small` elle est 1GiB. Les profils s'appliquent dans l'ordre de la liste et
le dernier l'emporte : l'ordre doit donc être choisi avec soin (profil de base d'abord, profil de taille en dernier).

## Tailles de disque 10/20/40 Gio

Non applicables avec le backend `dir`. Une instance créée avec `root,size=10GiB` démarre sans erreur, mais `df -h /` y montre
tout le disque de l'hôte (99 Go) : le quota n'est pas appliqué. Il faudrait un backend qui gère les quotas (btrfs, zfs ou lvm).
