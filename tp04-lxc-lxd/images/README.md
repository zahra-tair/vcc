# Exercice 7 : snapshots, clonage et images

Commandes : `lxc snapshot ct01 initial`, `lxc copy ct01 ct-clone`, `lxc stop ct01`, `lxc restore ct01 initial`, `lxc start ct01`,
puis `lxc launch ubuntu:24.04 ct-template`, préparation, `lxc stop ct-template`, `lxc publish ct-template --alias bd2c-ubuntu`, `lxc image list`.
Script : `scripts/create-image.sh` (prépare le modèle et publie l'image ; idempotent).

## Image publiée

| Alias | Base | Taille | Contenu ajouté |
|---|---|---|---|
| bd2c-ubuntu | Ubuntu 24.04 LTS | 293 Mio | python3, openssh-server, curl, git, vim |

## Contrôles

**7.1 Fichier créé après le snapshot, puis restauration.** `avant.txt` (créé avant le snapshot) existe toujours ; `apres.txt`
(créé après) a disparu : la restauration ramène l'instance à l'état exact du snapshot.

**7.2 Modification du clone.** `clone.txt`, créé dans `ct-clone`, n'existe pas dans `ct01`. Un clone est une nouvelle instance
indépendante : la source reste inchangée.

**7.3 Secrets et identifiants à nettoyer avant publication.**

- clés SSH de l'hôte (`/etc/ssh/ssh_host_*`) : sinon toutes les instances auraient la même identité ;
- `/etc/machine-id` : identifiant unique de l'instance ;
- état et journaux de cloud-init (`cloud-init clean --logs`) : le user-data peut contenir des clés ou des mots de passe ;
- historiques shell, clés autorisées et clés privées éventuelles, jetons ou mots de passe laissés dans des fichiers ;
- caches `apt`, fichiers temporaires et journaux.

Vérification sur une nouvelle instance `ct-test-image` lancée depuis `bd2c-ubuntu` : `cloud-init status` = done,
`machine-id` différent de celui de ct01, nouvelles clés d'hôte SSH générées, SSH actif (`ssh.socket`, port 22 en écoute),
Python 3.12.3 et Git présents, aucun historique dans `/root`, `authorized_keys` vide.
