# Exercice 8 : cloud-init dans LXD

Modèle : `templates/user-data.yml.j2` (la clé publique est la variable `ssh_public_key`, aucune clé n'est versionnée).
Fichier réel généré hors du dépôt, puis appliqué avec les commandes du TP :

    lxc init ubuntu:24.04 ct-web -p default -p medium
    lxc config set ct-web cloud-init.user-data - < user-data.yml
    lxc start ct-web
    lxc exec ct-web -- cloud-init status --wait

## Résultats

- `cloud-init status --wait` : `status: done`.
- `id clouduser` : utilisateur créé, membre du groupe `sudo`.
- `python3 --version` : 3.12.3 ; `git --version` : 2.43.0.
- Connexion `ssh clouduser@<IP>` par clé réussie, et `sudo -n true` réussi (sudo sans mot de passe).

## Contrôles

**8.1 Paramètres à définir avant le premier démarrage.** L'utilisateur (nom, groupes, shell, droits sudo), sa clé publique SSH,
les paquets à installer et l'interdiction de l'authentification par mot de passe (`ssh_pwauth: false`).
Ils sont fournis par `cloud-init.user-data` avant `lxc start` : cloud-init ne s'exécute qu'au premier démarrage de l'instance,
une modification ultérieure du user-data n'est pas rejouée.

**8.2 Vérifications.** `cloud-init status --wait` (done, sans erreur), `id clouduser` (présence et groupes),
`python3 --version` et `git --version` (paquets), puis `ssh clouduser@IP` avec la clé (connexion).

**8.3 Distinguer les causes d'un échec SSH.**

- Erreur réseau : pas d'adresse IP dans `lxc list`, `ping` sans réponse, ou SSH qui expire (« timed out » / « No route to host »).
- Clé incorrecte : la connexion s'établit mais est refusée (« Permission denied (publickey) ») ; on vérifie
  `/home/clouduser/.ssh/authorized_keys` et le journal de cloud-init.
- Service arrêté : la connexion est refusée immédiatement (« Connection refused ») ; on vérifie dans le conteneur
  que le port 22 écoute (`ss -tln`) et l'état de `ssh` ou `ssh.socket`.
