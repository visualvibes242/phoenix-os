# Fichiers inclus dans le système Live

Les fichiers de ce dossier sont copiés dans le système de fichiers de l'image par Debian Live Build.

- `etc/lightdm/lightdm.conf.d/50-phoenix-live-autologin.conf` active l'ouverture automatique de la session Live jetable. Ce réglage n'est pas destiné à une installation persistante.
- `usr/share/backgrounds/phoenix-os/phoenix-default.svg` fournit le fond d'écran Phoenix. Il utilise une base sombre unie, des formes sobres et l'accent orange sans halo ni dégradé décoratif. Ce fichier ne doit pas être modifié par les scripts.
- `usr/share/themes/Phoenix/` contient les styles GTK et Xfwm4. Le rendu doit être validé dans la session XFCE de l'ISO.
- `usr/share/icons/Phoenix/` contient le jeu SVG initial ; les icônes absentes héritent d'Adwaita.
- `etc/skel/.config/xfce4/` fournit les réglages initiaux de fond d'écran, thème, menu, panneaux, notifications et raccourcis aux nouveaux profils Live.
- `etc/xdg/xfce4/panel/docklike.rc` fournit les préférences initiales du dock Docklike.
- `usr/lib/phoenix-os/phoenix-wallpaper-init` et `etc/xdg/autostart/phoenix-wallpaper-init.desktop` appliquent le fond Phoenix à chaque écran connecté lors de la première session (voir ci-dessous).

## Application du fond d'écran

XFCE enregistre le fond par écran, sous le nom du connecteur X11 (`monitorVirtual-1` en VM, `monitoreDP-1` sur un portable). L'ancienne configuration ne déclarait que `monitor0`, qui ne correspond à aucun écran réel : XFCE retombait alors sur le fond Debian. Trois mécanismes se complètent désormais :

1. `xfce4-desktop.xml` déclare les noms de connecteurs les plus courants (VM et écran interne de portable).
2. Au premier démarrage de session, `phoenix-wallpaper-init` lit les écrans connectés avec `xrandr` et applique le fond à chacun, pour chaque espace de travail. Un marqueur dans `~/.config/phoenix-os/` empêche de réécraser un fond choisi ensuite par l'utilisateur. Si aucun écran n'est détecté, le marqueur n'est pas posé et le script réessaie à la session suivante.
3. Le hook `config/hooks/normal/0500-phoenix-wallpaper.hook.chroot` fait pointer l'alternative Debian `desktop-background` vers le fond Phoenix : même un écran inconnu reçoit le fond Phoenix au lieu du fond Debian.

Vérification en session Live : `xfconf-query -c xfce4-desktop -l -v | grep last-image` doit afficher `/usr/share/backgrounds/phoenix-os/phoenix-default.svg` pour l'écran actif, et `update-alternatives --display desktop-background` doit indiquer ce même fichier.

Le profil du bureau vise un dock flottant et centré en bas, dimensionné selon son contenu, et une capsule système séparée en haut à droite. Les plugins, les thèmes et le comportement réel de ces panneaux doivent être vérifiés dans une session graphique. Les fichiers présents ne constituent pas une preuve de validation visuelle.
