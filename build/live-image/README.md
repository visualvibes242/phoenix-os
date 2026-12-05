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
- `xfce4-keyboard-shortcuts.xml` associe `Super+G` (touche Windows + G) à l'application Phoenix Gaming Mode installée dans `/usr/share/phoenix-game-mode/`. La configuration est copiée depuis `/etc/skel` pour la session Live ; le déclenchement réel doit encore être vérifié dans XFCE.

Whisker Menu est fourni par le paquet Debian `xfce4-whiskermenu-plugin`. XFCE Notify Daemon fournit le serveur de notifications et le plugin de journal. La configuration exacte et l'identifiant du plugin doivent être validés dans l'ISO Debian 13.

## Phoenix Control Center — prototype

Une première application GTK4 est ajoutée au système Live :

- Onglet **Notifications** : emplacement prévu pour l'historique et les réglages ; un bouton ouvre les paramètres XFCE existants.
- Onglet **Quick Controls** : cartes d'état pour réseau, Bluetooth et audio.
- NetworkManager et BlueZ sont interrogés via D-Bus pour les états réseau, Wi-Fi et Bluetooth.
- Les demandes de bascule Wi-Fi et Bluetooth nécessitent une confirmation explicite et passent par les API natives, avec les autorisations normales de la session.
- Le panneau audio liste les sorties et entrées, permet de choisir le périphérique par défaut, de régler le volume et le mute, et de gérer le volume/mute des applications en lecture.
- Les commandes audio utilisent `pactl` dans la session utilisateur via la compatibilité PulseAudio de PipeWire.
- Aucun `sudo`, shell administrateur ou helper privilégié personnalisé n'est utilisé.
- Le gestionnaire d'écran liste les rétroéclairages sysfs ; la luminosité peut être appliquée via `brightnessctl` uniquement si les permissions de la session le permettent, avec une plage de 5 à 100 %.
- Le Screen Cropper vérifie la géométrie puis dessine un aperçu schématique 2D proportionnel : orange pour la zone conservée, gris pour la zone exclue. Ce n'est ni une capture réelle de l'écran ni un recadrage appliqué.
- Un script Screen Mask autonome et expérimental utilise une fenêtre dock X11 noire et les struts EWMH ; il refuse les configurations multi-écrans et vérifie `_NET_WORKAREA`. Il n'est pas intégré au Control Center et n'est pas validé à ce stade.
- Le prototype Bluetooth agit sur le premier adaptateur détecté ; la sélection multi-adaptateur reste à faire.
- Les profils audio avancés, l'égaliseur et les effets ne sont pas implémentés. Le premier prototype séparé de Phoenix Gaming Mode est installé dans `/usr/share/phoenix-game-mode/` et apparaît dans le menu des applications ; il gère quatre profils et lance les commandes configurées, avec intégration facultative à `gamemoderun` et `mangohud` lorsqu'ils sont installés. Il ne change pas encore les notifications, les priorités ou les services de fond. Le réglage de luminosité est conditionnel aux permissions du périphérique et de la session utilisateur.
- Les paquets `python3-gi`, `gir1.2-gtk-4.0`, `python3-xlib`, `bluez` et `pulseaudio-utils` fournissent les dépendances des prototypes. Phoenix Gaming Mode réutilise les bindings GTK4 déjà installés ; `gamemode` et `mangohud` restent des intégrations facultatives non incluses par défaut.

Il s'agit toujours d'une fenêtre d'application, pas du panneau coulissant final. Les commandes D-Bus, l'autorisation réelle, la compatibilité JSON de pactl, les dialogues GTK, le comportement EWMH/Xfwm4 du Screen Mask et le comportement matériel doivent être testés dans l'ISO avant de considérer ces fonctions comme validées.

## Limites

La configuration et l'application n'ont pas encore été compilées ni testées dans une ISO. Aucun résultat de build ou de test matériel n'est revendiqué.
