# Bureau Phoenix — base XFCE

## Objectif visuel

La direction artistique et les règles communes sont détaillées dans [le système visuel Phoenix](../../docs/design-system.md). Ce document distingue les choix déjà présents dans le prototype des éléments encore à concevoir et à valider.

Construire un bureau familier et personnalisable, inspiré de Windows 11 et de SteamOS sans les copier : barre compacte en bas, éléments visuellement équilibrés, fond sombre, accent Phoenix orange discret et animations sobres.

## Raccourcis clavier

La convention de raccourcis Phoenix est décrite dans [keyboard-shortcuts.md](../../docs/keyboard-shortcuts.md). Les combinaisons y sont classées entre actions déjà fournies par XFCE, intégrations à réaliser et réservations futures. Elles ne seront activées par défaut qu'après vérification des conflits et tests sur une session XFCE/Xfwm4.

## Menu Phoenix — premier profil

Le prototype utilise **Whisker Menu**, fourni par Debian 13 via le paquet `xfce4-whiskermenu-plugin`.

- nom du bouton : Phoenix ;
- recherche intégrée ;
- catégories d'applications ;
- favoris réorganisables ;
- applications récemment lancées ;
- accès aux paramètres, au verrouillage et à la déconnexion ;
- favoris initiaux : gestionnaire de fichiers, terminal et gestionnaire de paramètres XFCE.

Le moteur recherche les applications et leurs descriptions ; il ne constitue pas encore la recherche globale Phoenix de fichiers, réglages et commandes.

## Notifications et contrôles rapides

La direction fonctionnelle est décrite dans [notification-center.md](notification-center.md).

Le prototype s'appuie sur XFCE Notify Daemon :
- notifications standard via D-Bus ;
- préférences initiales dans `xfce4-notifyd.xml` ;
- plugin d'historique ajouté à la barre.

L'interface Phoenix finale conservera deux onglets séparés :
1. **Notifications** : historique, regroupement par application, priorités et Ne pas déranger.
2. **Contrôles rapides** : Wi-Fi, Bluetooth, audio, luminosité, Game Mode, profils d'alimentation et paramètres.

**Important :** les deux onglets Phoenix ne sont pas encore développés. Les bascules de contrôle rapide ne sont pas encore reliées aux services système. Le plugin d'historique et les paramètres Notifyd doivent être vérifiés sur l'ISO.

## État du prototype Live

La configuration initiale est injectée depuis :

`build/live-image/config/includes.chroot/etc/skel/.config/xfce4/`

Elle comprend :
- fond d'écran Phoenix SVG ;
- thème GTK sombre Adwaita et icônes Adwaita ;
- barre XFCE inférieure compacte ;
- menu Whisker configuré avec le nom Phoenix ;
- fenêtres ouvertes sous forme d'icônes ;
- zone de notification, horloge et plugin d'historique des notifications ;
- préférences de base du démon de notifications.

La barre utilise les plugins `whiskermenu`, `tasklist`, `systray`, `clock` et le plugin d'historique XFCE.

## Limites connues

- Le menu utilise encore l'apparence standard de Whisker.
- Les favoris doivent être vérifiés par rapport aux fichiers .desktop présents dans l'image.
- La recherche globale Win+F et les actions système Phoenix ne sont pas encore implémentées.
- Le centre de notifications Phoenix et ses contrôles rapides restent à développer.
- Le rendu, le centrage, les plugins et la résolution 1366×768 doivent être validés sur l'ISO.

## Prochaines étapes

1. Construire l'ISO et valider barre, menu et notifications.
2. Ajuster dimensions, espacement, icônes et comportement.
3. Développer le panneau Phoenix à deux onglets et connecter les services système.
4. Développer la recherche globale.
5. Créer progressivement le thème GTK et les ressources visuelles Phoenix.

Ne pas déclarer une fonction comme opérationnelle avant qu'elle ait été construite et testée.
