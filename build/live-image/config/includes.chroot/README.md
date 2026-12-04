# Fichiers inclus dans le système Live

Les fichiers de ce dossier sont copiés tels quels dans le système de fichiers de l'image Live par Debian Live Build.

- `etc/lightdm/lightdm.conf.d/50-phoenix-live-autologin.conf` active l'ouverture automatique de la session Live `user` dans XFCE. Ce réglage est réservé au prototype Live jetable.
- `usr/share/backgrounds/phoenix-os/phoenix-default.svg` fournit un premier fond d'écran vectoriel Phoenix.
- `etc/skel/.config/xfce4/...` fournit des réglages initiaux pour les nouveaux profils utilisateurs créés à partir de `/etc/skel`.

Ces réglages constituent une première base visuelle, pas le thème final. Ils devront être vérifiés dans une session XFCE réelle, notamment le nom du moniteur détecté par XFCE et la prise en compte des paramètres du fond d'écran.
