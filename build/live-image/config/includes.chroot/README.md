# Fichiers inclus dans le système Live

Les fichiers de ce dossier sont copiés dans le système de fichiers de l'image par Debian Live Build.

- `etc/lightdm/lightdm.conf.d/50-phoenix-live-autologin.conf` active l'ouverture automatique de la session Live jetable. Ce réglage n'est pas destiné à une installation persistante.
- `usr/share/backgrounds/phoenix-os/phoenix-default.svg` fournit le fond d'écran Phoenix. Il utilise une base sombre unie, des formes sobres et l'accent orange sans halo ni dégradé décoratif. Ce fichier ne doit pas être modifié par les scripts.
- `usr/share/themes/Phoenix/` contient les styles GTK et Xfwm4. Le rendu doit être validé dans la session XFCE de l'ISO.
- `usr/share/icons/Phoenix/` contient les icônes propres à Phoenix (tuiles colorées Game Mode, Code Mode, Control Center, lanceur) ; les autres applications héritent des icônes couleur de Papirus-Dark, puis d'Adwaita.
- `etc/skel/.config/xfce4/` fournit les réglages initiaux de fond d'écran, thème, menu, panneaux, notifications et raccourcis aux nouveaux profils Live.
- `etc/xdg/xfce4/panel/docklike-7.rc` fournit les applications épinglées et les indicateurs du dock. Le nom suit l'identifiant du plugin dans `xfce4-panel.xml` (plugin-7) : sans ce suffixe, Docklike ignore le fichier.
- `usr/lib/phoenix-os/phoenix-wallpaper-init` et `etc/xdg/autostart/phoenix-wallpaper-init.desktop` appliquent le fond Phoenix à chaque écran connecté lors de la première session (voir ci-dessous).

## Application du fond d'écran

XFCE enregistre le fond par écran, sous le nom du connecteur X11 (`monitorVirtual-1` en VM, `monitoreDP-1` sur un portable). L'ancienne configuration ne déclarait que `monitor0`, qui ne correspond à aucun écran réel : XFCE retombait alors sur le fond Debian. Trois mécanismes se complètent désormais :

1. `xfce4-desktop.xml` déclare les noms de connecteurs les plus courants (VM et écran interne de portable).
2. Au premier démarrage de session, `phoenix-wallpaper-init` lit les écrans connectés avec `xrandr` et applique le fond à chacun, pour chaque espace de travail. Un marqueur dans `~/.config/phoenix-os/` empêche de réécraser un fond choisi ensuite par l'utilisateur. Si aucun écran n'est détecté, le marqueur n'est pas posé et le script réessaie à la session suivante.
3. Le hook `config/hooks/normal/0500-phoenix-wallpaper.hook.chroot` fait pointer l'alternative Debian `desktop-background` vers le fond Phoenix : même un écran inconnu reçoit le fond Phoenix au lieu du fond Debian.

Vérification en session Live : `xfconf-query -c xfce4-desktop -l -v | grep last-image` doit afficher `/usr/share/backgrounds/phoenix-os/phoenix-default.svg` pour l'écran actif, et `update-alternatives --display desktop-background` doit indiquer ce même fichier.

Le profil du bureau vise un dock flottant et centré en bas, dimensionné selon son contenu, et une capsule système séparée en haut à droite. Les plugins, les thèmes et le comportement réel de ces panneaux doivent être vérifiés dans une session graphique. Les fichiers présents ne constituent pas une preuve de validation visuelle.

## Dock

- Panneau `panel-2` de `xfce4-panel.xml` : centré en bas, largeur ajustée au contenu, masquage intelligent (il ne se cache que si une fenêtre le chevauche).
- `background-style=0` : le fond translucide, la bordure discrète et les coins arrondis (16 px) viennent de `usr/share/themes/Phoenix/gtk-3.0/gtk.css`. La translucidité exige le compositeur xfwm4 ; sans lui, le fond reste opaque.
- Applications épinglées : Fichiers, Firefox ESR, Terminal, Code Mode, Game Mode, Control Center. Épingler ou retirer : clic droit sur une icône du dock.
- Indicateur d'application ouverte : points dessinés par Docklike, orange pour la fenêtre active, gris pour les autres.
- Limite connue : `xfce4-panel` reste collé au bord de l'écran. Un vrai décalage « flottant » demanderait un autre dock (Plank, dont la disponibilité dans Trixie est à vérifier) ; ce choix est laissé ouvert.
