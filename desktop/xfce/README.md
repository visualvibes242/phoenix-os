# Bureau Phoenix — base XFCE

## Objectif visuel

Construire un bureau familier et personnalisable, inspiré de Windows 11 et de SteamOS sans les copier : barre compacte en bas, éléments visuellement équilibrés, fond sombre, accent Phoenix orange discret et animations sobres.

## État du prototype Live

La configuration initiale est injectée depuis :

`build/live-image/config/includes.chroot/etc/skel/.config/xfce4/xfconf/xfce-perchannel-xml/`

Elle comprend actuellement :

- un fond d'écran Phoenix SVG ;
- le thème GTK sombre Adwaita et les icônes Adwaita ;
- une barre XFCE inférieure compacte ;
- le menu Applications renommé Phoenix ;
- les fenêtres ouvertes sous forme de boutons/icônes ;
- la zone de notification et l'horloge.

La barre utilise les plugins natifs `applicationsmenu`, `tasklist`, `systray` et `clock` afin de limiter les dépendances supplémentaires.

## Limites connues

- Le menu est encore le menu Applications standard de XFCE ; il ne s'agit pas du futur menu Phoenix.
- Les applications ne peuvent pas encore être épinglées dans une interface Phoenix dédiée.
- La barre n'est pas encore une barre intelligente avec recherche, profils ou intégration Game Mode.
- Le rendu exact, le centrage, la largeur et les icônes doivent être validés sur l'ISO, notamment en 1366×768.
- La zone de notification dépend des applications et services réellement lancés dans la session.

## Prochaines étapes

1. Construire l'ISO et valider la configuration de la barre.
2. Ajuster dimensions, espacement, icônes et comportement après observation.
3. Concevoir le menu Phoenix (recherche locale, favoris, catégories et commandes).
4. Définir le centre de notifications et les contrôles rapides.
5. Créer progressivement le thème GTK et les ressources visuelles Phoenix.

Ne pas déclarer une fonction comme opérationnelle avant qu'elle ait été construite et testée.
