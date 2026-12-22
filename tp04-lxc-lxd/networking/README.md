# Exercice 4 : réseaux des conteneurs

Commandes : `lxc network show lxdbr0`, `lxc list`, `lxc exec ct01 -- ip addr`, `lxc exec ct01 -- ip route`,
`lxc exec ct01 -- getent hosts ubuntu.com`, puis `ping` (ct01 vers ct02, vers 1.1.1.1 et vers ubuntu.com).

## Schéma du chemin conteneur vers l'extérieur

    ct01 (eth0, 10.10.10.163/24)
      |  paire veth
    lxdbr0 (bridge, 10.10.10.1/24 : DHCP + DNS + passerelle)
      |  routage de l'hôte + NAT (masquerade)
    ens33 (hôte, 192.168.171.132)
      |
    passerelle VMware 192.168.171.2 --> Internet

    ct02 (10.10.10.73) est branché sur le même bridge : ct01 et ct02 communiquent directement, sans NAT.

## Tests

| Test | Résultat |
|---|---|
| IP de ct01 | 10.10.10.163/24 (DHCP) |
| Route par défaut de ct01 | via 10.10.10.1 (lxdbr0) |
| IP de ct02 | 10.10.10.73/24 |
| ct01 vers ct02 (par nom et par IP) | 3/3 reçus, 0 % de perte |
| ct01 vers 1.1.1.1 (IP) | 3/3 reçus, 0 % de perte |
| ct01 vers ubuntu.com (nom) | 3/3 reçus, 0 % de perte |
| `getent hosts ubuntu.com` | résolu (adresses IPv6 2620:2d:4000:1::26 à ::28) |

## Contrôles

**4.1 Paramètres de ct01.** IP 10.10.10.163, préfixe /24, passerelle 10.10.10.1, résolution DNS de `ubuntu.com` réussie.

**4.2 Échec DNS ou échec réseau.** Le test par adresse IP (1.1.1.1) ne dépend pas du DNS : s'il réussit mais que le test par nom échoue,
le DNS est en cause. S'il échoue aussi, le problème est dans le réseau (adresse, route, NAT ou pare-feu).
Entre conteneurs, `ping ct02` réussit grâce à la résolution interne des noms de LXD (`ct02.lxd`) et à la liaison directe sur le bridge.

**4.3 Trajet et rôle du NAT.** Le paquet quitte eth0 de ct01, traverse la paire veth jusqu'au bridge lxdbr0, puis l'hôte le route
vers ens33 en remplaçant l'adresse source privée 10.10.10.x par celle de l'hôte (NAT) ; la passerelle VMware l'envoie ensuite vers Internet.
Le NAT permet aux réponses de revenir et garde les conteneurs inaccessibles depuis l'extérieur.

## Incident

Au premier démarrage, ct01 n'obtenait pas d'adresse : le pare-feu ufw de l'hôte bloquait le bridge. Les règles
`ufw allow in on lxdbr0`, `ufw route allow in on lxdbr0` et `ufw route allow out on lxdbr0` ont corrigé le problème.
