# Bureau Phoenix — base XFCE

## Direction visuelle

La direction est définie dans [le système visuel Phoenix](../../docs/design-system.md) : clarté de Windows 11, navigation gaming de SteamOS et touche futuriste discrète. Pas de néons omniprésents, de dégradés décoratifs ni d'effets « IA ».

## Thèmes intégrés au prototype

- Thème GTK Phoenix (GTK 3 et GTK 4) : `build/live-image/config/includes.chroot/usr/share/themes/Phoenix/`.
- Décorations Xfwm4 Phoenix : `.../usr/share/themes/Phoenix/xfwm4/`.
- Thème d'icônes Phoenix : `build/live-image/config/includes.chroot/usr/share/icons/Phoenix/`.
- Le profil Live sélectionne les thèmes Phoenix GTK, Xfwm4 et icônes.

### Règles du jeu d'icônes

Les icônes Phoenix utilisent un tracé vectoriel simple, des extrémités arrondies, une épaisseur constante de 2,4 px et une vue 48×48. Le gris ardoise `#AAB4C0` domine ; l'orange `#F08A36` n'apparaît que sur un détail utile. Aucun dégradé, halo, ombre, volume 3D, emoji ou flamme décorative. Les noms non fournis héritent d'Adwaita : mieux vaut un fallback cohérent qu'un pictogramme inventé et illisible.

Le jeu initial couvre quelques actions, applications Phoenix, emplacements, périphériques et états. Il ne prétend pas remplacer toutes les icônes du bureau.

## Menu et navigation

Le prototype utilise Whisker Menu avec recherche, catégories, favoris réorganisables et applications récentes. Son moteur ne constitue pas encore la recherche globale Phoenix. Le centre de notifications Phoenix et ses contrôles rapides restent à développer.

## État et validation

Les fichiers de thème et la sélection dans le profil Live sont intégrés. Les icônes et curseurs Adwaita restent le fallback pour les noms non couverts et pour le pointeur.

**À tester sur l'ISO :** chargement des thèmes, rendu des icônes à 16/22/24/48 px, lisibilité sur fond clair et sombre, cohérence des applications et consommation mémoire. L'intégration des fichiers ne vaut pas validation visuelle en session XFCE.
