# Bureau Phoenix — base XFCE

## Direction visuelle

La direction est définie dans [le système visuel Phoenix](../../docs/design-system.md) : clarté de Windows 11, navigation gaming de SteamOS et touche futuriste discrète. Le dock emprunte le principe d'un dock macOS — flottant, centré et ajusté à son contenu — sans copier son habillage. Pas de néons omniprésents, de dégradés décoratifs ni d'effets « IA ».

## Thèmes et identité

- Thème GTK Phoenix (GTK 3 et GTK 4) : `build/live-image/config/includes.chroot/usr/share/themes/Phoenix/`.
- Décorations Xfwm4 Phoenix : `.../usr/share/themes/Phoenix/xfwm4/`.
- Thème d'icônes Phoenix : `build/live-image/config/includes.chroot/usr/share/icons/Phoenix/`.
- Fond d'écran Phoenix : `/usr/share/backgrounds/phoenix-os/phoenix-default.svg`.
- Le profil Live sélectionne les thèmes Phoenix GTK, Xfwm4 et icônes.

### Règles du jeu d'icônes

Les icônes Phoenix utilisent un tracé vectoriel simple, des extrémités arrondies, une épaisseur constante de 2,4 px et une vue 48×48. Le gris ardoise `#AAB4C0` domine ; l'orange `#F08A36` n'apparaît que sur un détail utile. Aucun dégradé, halo, ombre, volume 3D, emoji ou flamme décorative. Les noms non fournis héritent d'Adwaita : mieux vaut un fallback cohérent qu'un pictogramme inventé et illisible.

## Menu Phoenix

Le prototype conserve **Whisker Menu** pour fournir un lanceur léger pendant que le menu Phoenix définitif est développé.

- Bouton Phoenix compact avec icône de grille ; le nom reste accessible via l'infobulle.
- Recherche intégrée et catégories fournies par Whisker.
- Favoris initiaux : gestionnaire de fichiers, terminal, paramètres XFCE, Phoenix Control Center et Phoenix Gaming Mode.
- Dimensions initiales du menu : 560×500 px.

## Dock et zone système

Le bas de l'écran n'est plus une barre des tâches longue. Il utilise **Docklike Taskbar**, un plugin XFCE léger qui regroupe les fenêtres sous leurs icônes et permet d'épingler des applications.

- Dock flottant, centré horizontalement et dimensionné automatiquement selon son contenu.
- Lanceur Phoenix séparé des applications épinglées.
- Applications épinglées au départ : fichiers, terminal, Phoenix Control Center et Phoenix Gaming Mode.
- Icônes de 42–44 px, hauteur de dock de 56 px, surface sombre Phoenix, coins arrondis et indicateur actif orange discret.
- Aucun séparateur extensible dans le dock : il ne doit jamais réserver une grande zone vide.
- Capsule système indépendante en haut à droite : zone de notification, volume, alimentation/batterie si disponible, historique des notifications et horloge.
- Les notifications et l'horloge ne doivent pas être placées dans le dock.

Le Docklike plugin est documenté par Xfce comme une barre minimaliste où les fenêtres sont regroupées par icône et les applications peuvent être épinglées. Les aperçus de fenêtres restent désactivés pour préserver la mémoire sur le matériel modeste.

## Notifications et contrôles rapides

Le prototype s'appuie sur XFCE Notify Daemon et son plugin d'historique. L'interface Phoenix finale conservera deux onglets distincts : **Notifications** et **Contrôles rapides**. Le centre de notifications Phoenix complet et ses bascules système restent à développer ; la capsule supérieure n'est pas présentée comme leur remplacement.

## Validation et limites

- Le menu utilise toujours le moteur et la structure Whisker ; nous personnalisons sa configuration et son thème, pas son code interne.
- Les icônes absentes du thème Phoenix utilisent Adwaita.
- Le premier ISO a démarré, mais son bureau a échoué à la validation visuelle : fond Debian par défaut et panneau mal composé. Ce résultat n'est pas accepté comme rendu Phoenix.
- La nouvelle disposition Docklike + capsule système est configurée dans le dépôt, mais doit encore être reconstruite et testée dans l'ISO.
- Vérifier le fond d'écran sur le nom réel du moniteur XFCE, le rendu à 1366×768, le centrage du dock, les applications ouvertes/épinglées, la capsule supérieure et les infobulles.
- La recherche globale, le centre de notifications Phoenix et le thème clair restent à développer.

Ne pas déclarer un rendu comme validé avant la construction et le test de l'ISO.
