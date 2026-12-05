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

## Menu Démarrer Phoenix et barre des tâches

Le prototype conserve **Whisker Menu** et le panneau XFCE, plutôt que de réimplémenter des composants système.

- Bouton Phoenix compact avec icône de grille ; le nom reste accessible via l'infobulle.
- Recherche intégrée et catégories fournies par Whisker.
- Favoris initiaux : gestionnaire de fichiers, terminal, paramètres XFCE, Phoenix Control Center et Phoenix Gaming Mode.
- Applications ouvertes représentées par des icônes sans libellés pour garder une barre compacte.
- Zone de notification et horloge à droite.
- Dimensions initiales : barre de 48 px, icônes de 24 px, menu 560×500 px.

Le thème GTK Phoenix applique une surface sombre et des états de survol/sélection discrets au panneau et au menu. La géométrie et le rendu du centrage doivent être vérifiés sur l'ISO ; la configuration ne prouve pas encore le résultat visuel.

## Notifications et contrôles rapides

Le prototype s'appuie sur XFCE Notify Daemon et son plugin d'historique. L'interface Phoenix finale conservera deux onglets distincts : **Notifications** et **Contrôles rapides**. Ces deux onglets et leurs bascules système restent à développer.

## Validation et limites

- Le menu utilise toujours le moteur et la structure Whisker ; nous personnalisons sa configuration et son thème, pas son code interne.
- Les icônes absentes du thème Phoenix utilisent Adwaita.
- Le menu, les favoris et la barre doivent être vérifiés dans une session Debian 13 XFCE.
- Le rendu à 1366×768, le centrage, le comportement avec plusieurs fenêtres et les infobulles restent à tester.
- La recherche globale, le centre de notifications Phoenix et le thème clair restent à développer.

Ne pas déclarer un rendu comme validé avant la construction et le test de l'ISO.
