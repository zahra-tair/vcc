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

## Exercice 4 : premier playbook

Fichier : playbooks/common.yml (installation de git, curl et vim ; répertoire /opt/fsaccloud ;
groupe bd2c ; utilisateur etudiant ajouté à bd2c sans perdre ses autres groupes grâce à append: true ;
fichier /opt/fsaccloud/info.txt contenant le nom du projet).

Commandes : ansible-playbook playbooks/common.yml avec --syntax-check, puis --check --diff, puis exécution réelle.

Résultats :

- La simulation (--check) échoue sur la tâche de l'utilisateur : le groupe bd2c n'a pas été réellement créé,
  donc il n'existe pas encore. Le mode check est une simulation partielle, pas une garantie de succès.
- Première exécution réelle : failed=0, unreachable=0, changed=3 par machine.
- Deuxième exécution : changed=0, failed=0 (idempotence).
- Vérification : id etudiant montre bd2c et sudo ; info.txt contient FSACCloud.

Vocabulaire :

- Playbook : fichier YAML contenant une liste de plays.
- Play : associe un groupe de machines (hosts) à une liste de tâches.
- Tâche : un appel de module avec ses arguments (par exemple package ou file).
- become : exécuter la tâche avec des privilèges élevés (sudo) ; sans become, apt ou la création d'un utilisateur échouent.
- ok : l'état voulu était déjà atteint. changed : Ansible a modifié la machine. failed : la tâche a échoué.
  skipped : la tâche a été ignorée (condition when fausse). unreachable : la machine est injoignable (SSH).

## Exercice 5 : variables et facts

Fichiers : inventory/group_vars/all/main.yml (project_name, project_directory, common_packages),
inventory/host_vars/web01.yml (web_role, variable propre à web01) et playbooks/facts.yml.

Résultat : le playbook affiche "FSACCloud : Ubuntu" sur les 3 machines, et le rôle propre à web01
(les autres machines utilisent la valeur par défaut). failed=0.

- Variable : valeur que l'on fournit (project_name). Fact : information collectée automatiquement par Ansible
  sur la machine (distribution, mémoire, IP).
- Externaliser les variables (group_vars, host_vars) sépare les données du code : on réutilise le même playbook
  pour d'autres machines ou environnements en ne changeant que les variables.

## Exercice 6 : conditions et boucles

Fichiers : playbooks/multiplatform.yml, playbooks/loops.yml, inventory/group_vars/all/users.yml
(groupes extra_groups et liste users).

Résultats :

- multiplatform.yml : la tâche apt s'exécute (os_family = Debian), la tâche dnf est ignorée (skipped=1,
  os_family n'est pas RedHat), le répertoire /opt/fsaccloud est créé. failed=0.
- loops.yml : installation des paquets communs, création des groupes devs et admins et des utilisateurs
  dev01, dev02 et admin01 par boucle. Première exécution : changed ; seconde : changed=0.
- Vérification : getent passwd dev01 retourne l'utilisateur sur les 3 machines.

- when décide si une tâche s'exécute, selon un fact ou une variable : un même playbook s'adapte à plusieurs
  distributions (apt pour Debian et Ubuntu, dnf pour RedHat et Rocky) au lieu d'échouer sur la mauvaise.
- item représente l'élément courant de la liste parcourue par loop ; item.name et item.shell accèdent
  aux champs d'un élément quand la liste contient des dictionnaires.

## Exercice 7 : déployer Nginx

Fichier : playbooks/web.yml (installation de nginx avec apt, service démarré et activé, page d'accueil).
Après modification de la page, seul le module copy passe en changed ; curl sur l'IP de web01 retourne la nouvelle page.

- started démarre le service maintenant ; enabled le fait démarrer automatiquement à chaque démarrage de la machine.

## Exercice 8 : templates Jinja2

Fichiers : templates/index.html.j2, templates/nginx.conf.j2, inventory/group_vars/webservers.yml
(web_port, server_name, document_root) et playbooks/web.yml.

La page affiche des facts propres à chaque machine (nom, distribution, IP, mémoire). Le virtual host est déployé dans
/etc/nginx/conf.d/fsaccloud.conf avec une sauvegarde de l'ancien fichier (backup: true).
Vérification : curl -H "Host: fsaccloud.local" http://192.168.122.101:8080 retourne la page.

- Un template évalue les expressions {{ variable }} et les facts, donc le même fichier produit un résultat adapté à chaque
  machine ; copy dépose le fichier tel quel, sans substitution.

## Exercice 9 : handlers et idempotence

La configuration Nginx notifie le handler Recharger Nginx, exécuté en fin de play seulement si le fichier a changé.
Un bloc block / rescue valide la configuration avec nginx -t et restaure la sauvegarde si elle est invalide.

Preuves des exécutions :

- Exécutions 1 et 2 sans changement : changed=0, aucun handler.
- web_port passé à 8081 : le handler recharge Nginx et la page répond sur le port 8081.
- web_port passé à abc (invalide) : nginx -t échoue, la configuration précédente est restaurée (rescued=1),
  nginx -t est de nouveau valide et la page reste servie.
- Retour à 8080 : le handler recharge Nginx, la page répond sur le port 8080.

- Redémarrer systématiquement coupe les connexions en cours et provoque une interruption de service inutile ;
  reload applique la nouvelle configuration sans coupure, et seulement quand elle a réellement changé.

## Exercice 10 : rôles réutilisables

Rôles créés avec ansible-galaxy role init : common, nginx, postgresql et minio (ces deux derniers sont complétés aux
exercices 11 et 12). Les tâches des exercices 4 à 9 ont été déplacées dans roles/common et roles/nginx ; les templates
sont dans roles/nginx/templates (donc référencés sans ../templates) et le handler dans roles/nginx/handlers.

Fichiers : roles/common, roles/nginx, site.yml (play common sur all, play nginx sur webservers) et requirements.yml.

Résultat : ansible-playbook site.yml --syntax-check valide ; deux exécutions avec failed=0 et changed=0 ;
la page HTTP répond toujours sur le port 80 et sur le virtual host (port 8080).

- Les variables personnalisables sont dans defaults/main.yml parce que ce sont les valeurs de plus faible priorité :
  l'inventaire (group_vars, host_vars) ou la ligne de commande les remplace facilement. Les variables de vars/ du rôle
  ont une priorité élevée, donc difficiles à remplacer sans modifier le rôle : elles servent aux constantes internes.

## Exercice 11 : PostgreSQL et Vault

Fichiers : roles/postgresql (defaults, tasks), playbooks/database.yml, requirements.yml (collection community.postgresql),
inventory/group_vars/dbservers/main.yml (db_name, db_user) et inventory/group_vars/dbservers/vault.yml (chiffré avec Ansible Vault,
contient vault_db_password).

Adaptation à Ubuntu : paquets postgresql, python3-psycopg2 et acl installés avec apt ; le paquet initialise le cluster,
donc pas de tâche postgresql-setup --initdb (propre à Rocky).

Résultats :

- Première exécution : changed (installation, compte, base), failed=0. Seconde exécution : changed=0.
- sudo -u postgres psql -c "\l" : la base fsaccloud existe, propriétaire fsacapp.
- sudo -u postgres psql -c "\du" : le compte fsacapp n'a aucun attribut (ni superuser, ni createdb, ni createrole).
- PostgreSQL n'écoute qu'en local (127.0.0.1:5432 et [::1]:5432).

Le mot de passe Vault n'est pas dans le dépôt (il est fourni par le fichier désigné par ANSIBLE_VAULT_PASSWORD_FILE
ou par l'option --ask-vault-pass).

- Une application n'utilise pas le compte postgres (superutilisateur) : si elle est compromise, l'attaquant contrôle tout
  le serveur de base de données. Un compte dédié, propriétaire de sa seule base, limite les dégâts (moindre privilège).
- Vault chiffre les secrets au repos, donc le dépôt peut être versionné sans exposer le mot de passe. no_log: true empêche
  Ansible d'afficher le mot de passe dans la sortie des tâches et dans les journaux.

## Exercice 12 : MinIO (stockage objet)

Rôle `roles/minio`, appliqué au groupe `objectstorage` (s301, 192.168.122.103).

Ce que fait le rôle :

- création d'un groupe et d'un utilisateur système `minio` (sans connexion), dossier de données `/srv/minio/data` en 0750 ;
- installation des binaires `minio` et `mc`, service systemd, fichier d'environnement en 0600 (identifiants issus de Vault, `no_log: true`) ;
- vérification de santé de l'API (`uri` avec nouvelles tentatives) ;
- création des buckets `raw`, `processed` et `warehouse` ;
- compte applicatif `fsacapp-s3` avec une politique S3 limitée au seul bucket `raw` (lecture/écriture) ;
- pare-feu ufw : SSH, API (9000) et console (9001) autorisés uniquement depuis les sources prévues, tout le reste refusé.

Résultats :

- Première exécution : changed, failed=0. Seconde exécution : changed=0 (rôle idempotent).
- `playbooks/minio-tests.yml` : le compte applicatif lit et écrit dans `raw` ; il est refusé sur `processed` et `warehouse`.
- ufw actif ; l'accès depuis une machine non autorisée est refusé.

Provenance des binaires :

MinIO Community n'est plus distribué en binaires officiels (dl.min.io répond 410 depuis octobre 2025, seul le code source est publié).
Les binaires ont donc été compilés depuis les sources avec Go sur la machine d'administration. Leurs empreintes SHA-256 sont
enregistrées dans `roles/minio/files/SHA256SUMS` (versionné). Les binaires eux-mêmes ne sont pas dans le dépôt (`.gitignore`).

Limites : les identifiants administrateur sont dans Vault ; la console (9001) n'est pas exposée hors des sources autorisées ; pas de TLS dans ce TP.

## Exercice 13 : mini-projet FSACCloud

Un seul point d'entrée : `site.yml`, qui applique le rôle `common` à toutes les machines, `nginx` à `webservers`,
`postgresql` à `dbservers` et `minio` à `objectstorage`.

Prérequis :

- collection `community.postgresql` (`ansible-galaxy collection install -r requirements.yml`) ;
- binaires `minio` et `mc` dans `roles/minio/files/` (non versionnés ; leurs empreintes sont dans `SHA256SUMS` et sont vérifiées par le rôle avant l'installation) ;
- mot de passe Vault fourni par `ANSIBLE_VAULT_PASSWORD_FILE` (fichier hors dépôt).

Paramètres principaux : `inventory/group_vars/` (projet, ports, base, utilisateurs) et `roles/*/defaults/main.yml`.
Les secrets sont dans `group_vars/dbservers/vault.yml` et `group_vars/objectstorage/vault.yml` (chiffrés).

Exécution :

    export ANSIBLE_VAULT_PASSWORD_FILE=$HOME/.vault_pass_tp3
    ansible-playbook site.yml
    ansible-playbook playbooks/tests.yml

Résultats :

- `site.yml` sur les trois machines : failed=0, unreachable=0. Deux exécutions successives : changed=0 partout (idempotence).
- `playbooks/tests.yml` : failed=0.
  - web01 : réponse 200 sur le port 80 et sur l'hôte virtuel `fsaccloud.local` (port 8080) ;
  - db01 : base `fsaccloud` présente, compte `fsacapp` non superutilisateur, PostgreSQL à l'écoute en local uniquement ;
  - s301 : tests S3 de `minio-tests.yml` réussis (accès au bucket `raw`, refus sur les autres).
- Restrictions d'accès : ufw sur s301 (SSH, API et console limités aux sources prévues, reste refusé) ; PostgreSQL non exposé au réseau.
