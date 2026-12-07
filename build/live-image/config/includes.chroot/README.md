# Fichiers inclus dans le système Live

Les fichiers de ce dossier sont copiés dans le système de fichiers de l'image par Debian Live Build.

- `etc/lightdm/lightdm.conf.d/50-phoenix-live-autologin.conf` active l'ouverture automatique de la session Live jetable. Ce réglage n'est pas destiné à une installation persistante.
- `usr/share/backgrounds/phoenix-os/phoenix-default.svg` fournit le fond d'écran Phoenix. Il utilise une base sombre unie, des formes sobres et l'accent orange sans halo ni dégradé décoratif.
- `usr/share/themes/Phoenix/` contient les styles GTK et Xfwm4. Le rendu doit être validé dans la session XFCE de l'ISO.
- `usr/share/icons/Phoenix/` contient le jeu SVG initial ; les icônes absentes héritent d'Adwaita.
- `etc/skel/.config/xfce4/` fournit les réglages initiaux de fond d'écran, thème, menu, panneaux, notifications et raccourcis aux nouveaux profils Live.
- `etc/xdg/xfce4/panel/docklike.rc` fournit les préférences initiales du dock Docklike.

Le profil du bureau vise un dock flottant et centré en bas, dimensionné selon son contenu, et une capsule système séparée en haut à droite. Les plugins, l'identifiant de moniteur XFCE, les thèmes et le comportement réel de ces panneaux doivent être vérifiés dans une session graphique. Les fichiers présents ne constituent pas une preuve de validation visuelle.
