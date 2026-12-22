# Exercice 5 : stockage persistant

Commandes : `lxc storage volume create default data`, `lxc storage volume attach default data ct01 /data`,
`lxc storage volume detach default data ct01`, `lxc storage volume attach default data ct02 /data`.
Description des volumes : `volumes.yml`.

## Volumes

| Volume | Usage | Point de montage prévu | Utilisateur du service |
|---|---|---|---|
| data | test de persistance (conservé) | /data | root |
| pgdata | PostgreSQL | /var/lib/postgresql | postgres (0700) |
| miniodata | MinIO | /srv/minio/data | minio (0750) |

Ils seront rattachés aux conteneurs de service à l'exercice 10, avant le déploiement des rôles Ansible.

## Preuve de persistance

Le fichier `test.txt` (contenu `BD2C`) a été écrit dans `/data` depuis ct01, le volume a été détaché de ct01 puis rattaché à ct02 :
`lxc exec ct02 -- cat /data/test.txt` affiche `BD2C`. Les volumes personnalisés `pgdata` et `miniodata` ont été créés et ne sont pas supprimés.

## Contrôles

**5.1 Où se trouve test.txt.** Dans le volume `data`, pas dans le disque racine de ct01. Sur l'hôte, il est dans
`/var/snap/lxd/common/lxd/storage-pools/default/custom/default_data/`, monté dans l'instance sur `/data`.

**5.2 Après rattachement à ct02.** Le contenu est identique (`BD2C`). Dans le conteneur, le répertoire `/data` et le fichier
appartiennent à `root` ; sur l'hôte, le même fichier appartient à l'UID 1000000 : LXD décale les UID des conteneurs non privilégiés.
Pour un service, le répertoire monté doit appartenir à l'utilisateur du service dans le conteneur (postgres, minio), avec des droits restreints.

**5.3 Conserver les données si une instance est supprimée.** Les données sont dans un volume séparé du disque racine :
supprimer l'instance ne supprime pas le volume, qui peut être rattaché à une nouvelle instance.
Une sauvegarde indépendante reste nécessaire : le volume est dans le même pool et sur le même disque que les instances, donc
une panne du disque, la suppression du volume ou une erreur d'administration le détruirait. Il faut exporter les volumes
(`lxc storage volume export`) vers un autre support ou une autre machine.
