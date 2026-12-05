# Phoenix OS — système visuel

**Statut :** spécification de conception et premier thème intégré au prototype  
**Portée :** bureau XFCE, Phoenix Control Center et futures applications Phoenix  
**Référence :** cahier des charges v1.0

## 1. Direction artistique

Phoenix doit ressembler à un véritable système moderne, maîtrisé et personnalisable. La direction combine la clarté et la cohérence de Windows 11 avec la navigation orientée gaming de SteamOS, sans copier leurs interfaces. La touche futuriste reste discrète et fonctionnelle.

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

Police initiale : Sans 10 dans XFCE, remplaçable par l'utilisateur. Les icônes doivent être homogènes, reconnaissables et disponibles hors ligne. Le jeu Phoenix sera choisi après inventaire des besoins.

Grille de 4 px ; espacements courants 8, 12, 16 et 24 px ; rayons généralement 6 à 10 px ; bordures discrètes ; ombres légères uniquement pour les fenêtres et menus flottants. Les composants partagés doivent définir leurs états normal, survol, focus, actif, désactivé et erreur.

## 4. Bureau et mouvement

- Barre inférieure compacte avec bouton Phoenix, fenêtres ouvertes en icônes et zone de notification.
- Menu Phoenix basé sur Whisker : recherche accessible, catégories et favoris utiles (fichiers, terminal, paramètres, Control Center, Gaming Mode).
- Barre initiale : 48 px de haut, icônes 24 px ; menu initial : 560×500 px. Ces dimensions restent à vérifier sur l'ISO à 1366×768.
- Fenêtres familières sans supprimer les comportements XFCE utiles.
- Transitions courtes, transparence modérée, ombres légères.
- Réduction des animations et profil visuel allégé prévus.

Le menu Whisker et le centre de notifications Phoenix restent des chantiers distincts.

## 5. Accessibilité et performance

Prévoir thèmes sombre/clair, taille de texte, contraste renforcé, curseurs et icônes alternatifs, réduction des animations, focus clavier visible et profils exportables. Les préférences d'accessibilité priment sur l'esthétique. Éviter flous, animations de fond et widgets gourmands ; mesurer CPU/RAM/GPU avant d'activer un effet.

## 6. État et validation

**Intégré dans les fichiers du prototype :**
- thème d'icônes Phoenix SVG initial (actions, applications, emplacements, périphériques et états), avec fallback Adwaita ;
- menu Whisker configuré avec bouton Phoenix, favoris utiles et recherche ;
- barre XFCE configurée avec boutons de fenêtres compacts, zone de notification et horloge ;
- règles GTK dédiées au panneau et au menu ;
- thème GTK Phoenix pour GTK 3 et GTK 4 ;
- décorations de fenêtres Xfwm4 Phoenix ;
- sélection de ces thèmes dans la configuration du profil Live ;
- fond d'écran Phoenix et barre XFCE compacte.

**Encore provisoire :**
- icônes non couvertes et curseur Adwaita via fallback ;
- menu Whisker standard, seulement configuré ;
- thème clair, palette d'erreur, jeu d'icônes Phoenix et personnalisation unifiée.

**À tester sur l'ISO :**
- chargement GTK 3/4 et Xfwm4 ;
- contraste, lisibilité et focus clavier ;
- rendu à 1366×768 ;
- cohérence des menus, dialogues et applications ;
- consommation mémoire sur matériel modeste.

L'intégration dans les fichiers ne vaut pas validation visuelle. Aucun rendu n'est déclaré validé sur le matériel avant un test réel de l'ISO.
