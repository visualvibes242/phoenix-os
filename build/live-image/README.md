# Phoenix OS Live — profil initial

Ce répertoire est le contexte de travail Debian Live Build pour le premier prototype.

La configuration est volontairement minimale : Debian 13 Trixie amd64, session XFCE, gestion réseau, audio et pile graphique Intel/Mesa générique.

## Configuration

À la racine de ce répertoire, exécuter :

```bash
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" --debian-installer false
```

Les listes de paquets sont sous `config/package-lists/`.

## Pourquoi pas d'installateur ?

Le premier objectif est de valider le démarrage et le matériel en mode Live. L'installateur est volontairement désactivé pour éviter toute confusion avec une installation réelle ou une modification des partitions.

## Session Live et identité visuelle initiale

Le dossier `config/includes.chroot/` ajoute quelques fichiers à l'image :

- LightDM ouvre automatiquement la session Live `user` dans XFCE. Cette ouverture automatique est uniquement destinée au prototype Live.
- Un fond d'écran SVG Phoenix est installé dans `/usr/share/backgrounds/phoenix-os/`.
- Les profils utilisateurs créés depuis `/etc/skel` reçoivent les premiers réglages XFCE : fond d'écran, thème sombre Adwaita et icônes Adwaita.
- `xfce4-panel.xml` définit une barre inférieure compacte : menu Whisker Phoenix, fenêtres ouvertes en icônes, zone de notification, horloge et plugin d'historique des notifications.
- `panel/whiskermenu-1.rc` configure les favoris, la recherche, les catégories et les commandes de session.
- `xfce4-notifyd.xml` fournit des préférences de départ pour les notifications.

Whisker Menu est fourni par le paquet Debian `xfce4-whiskermenu-plugin`. XFCE Notify Daemon fournit le serveur de notifications et le plugin de journal. La configuration exacte et l'identifiant du plugin doivent être validés dans l'ISO Debian 13.

## Phoenix Control Center — prototype d'interface

Une première application GTK4 est ajoutée au système Live :

- Onglet **Notifications** : emplacement prévu pour l'historique et les réglages ; un bouton ouvre les paramètres XFCE existants.
- Onglet **Quick Controls** : emplacements prévus pour réseau, Bluetooth, audio, affichage et performances.
- Les paquets `python3-gi` et `gir1.2-gtk-4.0` fournissent le runtime GTK4.
- L'application apparaît dans le menu sous « Phoenix Control Center ».

Les contrôles système ne sont pas encore connectés. Les intégrations NetworkManager, BlueZ, PipeWire, luminosité, Game Mode, les permissions Polkit et le comportement de panneau latéral restent à développer. Il s'agit actuellement d'une fenêtre d'application, pas encore du panneau coulissant final.

## Limites

La configuration et l'application n'ont pas encore été compilées ni testées dans une ISO. Les identifiants de plugins XFCE, les clés de configuration et le comportement réel devront être validés sur Debian 13.
