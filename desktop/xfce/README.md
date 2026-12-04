# Bureau Phoenix — base XFCE

## Objectif visuel

Construire un bureau familier et personnalisable, inspiré de Windows 11 et de SteamOS sans les copier : barre compacte en bas, éléments visuellement équilibrés, fond sombre, accent Phoenix orange discret et animations sobres.

## Menu Phoenix — premier profil

Le prototype utilise **Whisker Menu**, fourni par Debian 13 via le paquet `xfce4-whiskermenu-plugin`. Ce choix apporte une base légère et maintenue, sans développer un lanceur complet avant d'avoir validé le bureau.

Configuration de départ :

- nom du bouton : Phoenix ;
- recherche intégrée, avec le champ prêt à recevoir une saisie à l'ouverture ;
- catégories d'applications ;
- favoris réorganisables ;
- applications récemment lancées ;
- accès aux paramètres, au verrouillage de session et à la déconnexion ;
- favoris initiaux : gestionnaire de fichiers, terminal et gestionnaire de paramètres XFCE.

Les favoris sont un point de départ. L'utilisateur pourra les modifier depuis le menu. Le moteur de recherche porte sur les applications et leurs descriptions ; il ne constitue pas encore la recherche globale Phoenix de fichiers, réglages et commandes.

## État du prototype Live

La configuration initiale est injectée depuis :

`build/live-image/config/includes.chroot/etc/skel/.config/xfce4/`

Elle comprend actuellement :

- un fond d'écran Phoenix SVG ;
- le thème GTK sombre Adwaita et les icônes Adwaita ;
- une barre XFCE inférieure compacte ;
- le menu Whisker configuré avec le nom Phoenix ;
- les fenêtres ouvertes sous forme de boutons/icônes ;
- la zone de notification et l'horloge.

La barre utilise les plugins natifs `whiskermenu`, `tasklist`, `systray` et `clock`.

## Limites connues

- Le menu utilise encore le moteur et l'apparence standards de Whisker ; il n'est pas encore un menu Phoenix développé sur mesure.
- Les favoris initiaux doivent être vérifiés par rapport aux fichiers .desktop présents dans l'image construite.
- La recherche globale Win+F, les résultats de fichiers et les actions système Phoenix ne sont pas encore implémentés.
- Le centre de notifications et les contrôles rapides restent à développer.
- Le rendu exact, le centrage, la largeur et les icônes doivent être validés sur l'ISO, notamment en 1366×768.
- La zone de notification dépend des applications et services réellement lancés dans la session.

## Prochaines étapes

1. Construire l'ISO et valider la barre et le menu.
2. Ajuster dimensions, espacement, icônes et comportement après observation.
3. Développer la recherche globale Phoenix séparément du lanceur d'applications.
4. Définir le centre de notifications et les contrôles rapides.
5. Créer progressivement le thème GTK et les ressources visuelles Phoenix.

Ne pas déclarer une fonction comme opérationnelle avant qu'elle ait été construite et testée.
