# Phoenix OS — système visuel

**Statut :** spécification de conception ; première intégration visuelle testée et rejetée, nouvelle disposition en cours d'intégration  
**Portée :** bureau XFCE, Phoenix Control Center et futures applications Phoenix  
**Référence :** cahier des charges v1.0

## 1. Direction artistique

Phoenix doit ressembler à un véritable système moderne, maîtrisé et personnalisable. La direction combine la clarté et la cohérence de Windows 11 avec la navigation orientée gaming de SteamOS, sans copier leurs interfaces. La touche futuriste reste discrète et fonctionnelle. Le dock reprend le principe pratique du dock macOS, sans transformer le bureau en copie de macOS.

Principes : hiérarchie nette, surfaces sobres, profondeur légère, accent orange réservé aux actions importantes, densité adaptée à 1366×768, animations courtes et priorité à la lisibilité.

À éviter : néons omniprésents, dégradés décoratifs systématiques, verre excessif, panneaux surchargés, icônes 3D décoratives et interfaces ressemblant à des maquettes générées plutôt qu'à des produits utilisables.

## 2. Palette de référence

| Rôle | Couleur | Usage |
|---|---|---|
| Fond | `#15191F` | arrière-plan général |
| Surface | `#202630` | panneaux et menus |
| Surface élevée | `#303B49` | éléments flottants et survols |
| Texte principal | `#E8EDF3` | contenu courant |
| Accent Phoenix | `#F08A36` | action principale et focus |
| Succès | `#75B99A` | état positif |
| Avertissement | `#D8B66A` | attention non critique |
| Brume claire | `#E1E5EA` | référence de surface claire |

Le rouge d'erreur et la palette claire complète restent à définir et à vérifier. Ne jamais utiliser l'orange comme couleur d'erreur.

## 3. Typographie, icônes et composants

Police initiale : Sans 10 dans XFCE, remplaçable par l'utilisateur. Les icônes doivent être homogènes, reconnaissables et disponibles hors ligne. Le jeu Phoenix utilise un tracé vectoriel simple, des extrémités arrondies et une épaisseur cohérente ; les icônes absentes héritent d'Adwaita.

Grille de 4 px ; espacements courants 8, 12, 16 et 24 px ; rayons généralement 6 à 14 px ; bordures discrètes ; ombres légères uniquement pour les fenêtres et menus flottants. Les composants partagés doivent définir leurs états normal, survol, focus, actif, désactivé et erreur.

## 4. Bureau et mouvement

- **Dock inférieur :** flottant, centré, ajusté automatiquement à la largeur réelle de ses icônes et applications. Pas de panneau occupant artificiellement 55 % de l'écran ni de séparateur extensible qui crée un espace vide.
- **Moteur du dock :** Docklike Taskbar de XFCE ; fenêtres regroupées par icône et applications épinglées. Les aperçus de fenêtres restent désactivés pour préserver les ressources.
- **Lanceur Phoenix :** icône compacte distincte dans le dock ; Whisker fournit provisoirement recherche, catégories et favoris.
- **Favoris initiaux :** fichiers, terminal, Phoenix Control Center et Phoenix Gaming Mode.
- **Indicateur d'application active :** discret, orange Phoenix ; survol sobre, sans grossissement agressif ni animation permanente.
- **Capsule système supérieure droite :** zone de notification, volume, alimentation/batterie si disponible, historique des notifications et horloge. Elle est séparée du dock.
- **Dimensions initiales :** dock 56 px de haut, icônes 42–44 px ; capsule supérieure 36 px, icônes 18–20 px ; menu Whisker 560×500 px. Ces dimensions restent à valider sur l'ISO à 1366×768.
- **Fenêtres :** décorations Phoenix sobres, comportements XFCE utiles conservés.
- **Transitions :** courtes et limitées aux interactions ; aucune animation de fond ni effet coûteux.

Le centre de notifications Phoenix reste un chantier distinct, avec deux onglets : **Notifications** et **Contrôles rapides**.

## 5. Accessibilité et performance

Prévoir thèmes sombre/clair, taille de texte, contraste renforcé, curseurs et icônes alternatifs, réduction des animations, focus clavier visible et profils exportables. Les préférences d'accessibilité priment sur l'esthétique. Éviter flous, animations de fond et widgets gourmands ; mesurer CPU/RAM/GPU avant d'activer un effet.

## 6. État et validation

**Déjà présent dans le dépôt :**
- thème d'icônes Phoenix SVG initial et fallback Adwaita ;
- thème GTK Phoenix pour GTK 3 et GTK 4 ;
- décorations de fenêtres Xfwm4 Phoenix ;
- fond d'écran Phoenix SVG dans `/usr/share/backgrounds/phoenix-os/` ;
- configuration Whisker et favoris ;
- structure de Control Center GTK4 à deux onglets.

**Échec constaté sur le premier ISO :**
- le bureau affichait le fond Debian XFCE au lieu du fond Phoenix ;
- le menu et le panneau restaient visuellement trop proches de XFCE standard ;
- la barre inférieure était trop large et ses éléments système mal placés.
Ce rendu est explicitement rejeté ; la présence de fichiers dans le dépôt ne vaut pas validation à l'écran.

**Nouvelle intégration en cours :**
- Docklike Taskbar avec applications épinglées et fenêtres regroupées ;
- dock inférieur flottant, centré et ajusté à son contenu ;
- capsule système indépendante en haut à droite ;
- identité « Phoenix OS » pour la session Live ;
- dépendances SVG et plugins audio/réseau ajoutés à l'image.

**À tester sur le prochain ISO :**
- fond Phoenix réellement chargé sur le moniteur XFCE utilisé ;
- dock compact, centré, sans espace vide, avec icônes épinglées et fenêtres ouvertes ;
- capsule système supérieure droite, volume, batterie si disponible, notifications et horloge ;
- chargement GTK 3/4 et Xfwm4 ;
- contraste, lisibilité et focus clavier ;
- rendu à 1366×768 ;
- cohérence des menus, dialogues et applications ;
- consommation mémoire sur matériel modeste.

Aucun rendu n'est déclaré validé avant un nouveau build et un test visuel réel en VirtualBox.
