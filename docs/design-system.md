# Phoenix OS — système visuel

**Statut :** spécification de conception initiale  
**Portée :** bureau XFCE, Phoenix Control Center et futures applications Phoenix  
**Référence :** cahier des charges v1.0

## 1. Direction artistique

Phoenix doit donner une impression de système moderne, maîtrisé et personnalisable. La direction combine la clarté de Windows 11 et l'orientation gaming de SteamOS, sans reproduire leurs interfaces.

Principes :
- hiérarchie visuelle nette et lisible ;
- surfaces sobres, profondeur légère et accent orange réservé aux actions importantes ;
- densité raisonnable pour rester confortable sur un écran 1366×768 ;
- animations courtes et discrètes, désactivables ;
- cohérence entre bureau, menus, paramètres, notifications et applications ;
- priorité à la lisibilité plutôt qu'aux effets décoratifs.

Éviter les néons omniprésents, les dégradés décoratifs systématiques, le verre excessif, les panneaux surchargés et les éléments qui ressemblent à des maquettes générées plutôt qu'à une interface utilisable.

## 2. Palette de référence

### Thème sombre

| Rôle | Couleur | Usage |
|---|---|---|
| Fond | `#15191F` | arrière-plan général |
| Surface | `#202630` | panneaux, menus et cartes |
| Surface élevée | `#303B49` | éléments flottants et survols soutenus |
| Texte principal | `#E8EDF3` | titres et contenu courant |
| Accent Phoenix | `#F08A36` | action principale, sélection et focus |
| Succès | `#75B99A` | état positif |
| Avertissement | `#D8B66A` | attention non critique |
| Brume claire | `#E1E5EA` | surfaces et séparateurs du thème clair |

Le rouge d'erreur reste à définir après vérification du contraste avec les deux thèmes. Ne pas réutiliser l'orange Phoenix comme couleur d'erreur.

### Thème clair

Le thème clair doit être conçu comme une vraie palette, pas comme une inversion automatique du thème sombre. La couleur `#E1E5EA` est une référence de surface claire ; les couleurs de fond, de texte, de bordure et d'état devront être formalisées et vérifiées avant intégration.

### Règles d'utilisation

- L'accent Phoenix ne doit pas colorer tous les contrôles simultanément.
- Les états ne doivent jamais être distingués par la couleur seule : ajouter libellé, icône ou indication de forme.
- Vérifier le contraste du texte, des contrôles et du focus avant de figer les tokens.
- Les couleurs de statut doivent conserver le même sens dans toutes les applications.

## 3. Typographie et icônes

- Police d'interface initiale : Sans, taille de base 10 dans XFCE.
- Conserver une police système lisible et prévoir le remplacement par l'utilisateur.
- Utiliser une échelle typographique cohérente : titre de fenêtre, titre de section, texte courant, aide et métadonnées.
- Les icônes doivent être homogènes, reconnaissables et disponibles hors ligne.
- Ne pas dépendre d'icônes distantes ni d'une police d'icônes non installée.

Les tailles précises et le jeu d'icônes Phoenix seront décidés après validation du rendu sur l'ISO.

## 4. Formes, espacements et profondeur

Valeurs de départ proposées, à ajuster sur écran réel :
- grille d'espacement basée sur 4 px ;
- espacements courants : 8, 12, 16 et 24 px ;
- rayons modestes, généralement 6 à 10 px ;
- bordures fines et peu contrastées ;
- ombres légères uniquement pour distinguer les fenêtres et menus flottants.

Éviter les cartes imbriquées sans nécessité et les grands espaces vides qui réduisent la densité utile.

## 5. Composants communs

Les composants Phoenix devront partager les mêmes règles :
- boutons principal, secondaire, discret et destructif ;
- champs de saisie, listes, menus et sélecteurs ;
- interrupteurs et curseurs ;
- cartes d'information et de réglage ;
- onglets, panneaux latéraux et barres d'outils ;
- badges d'état et notifications ;
- dialogues de confirmation et d'erreur.

Chaque composant doit définir ses états normal, survol, focus clavier, actif, désactivé et erreur. Les actions destructives ou privilégiées doivent être explicites et confirmées.

## 6. Bureau et navigation

- Barre des tâches inférieure, compacte, avec menu Phoenix et fenêtres ouvertes.
- Menu Phoenix centré ou équilibré visuellement, recherche accessible et favoris personnalisables.
- Centre de notifications avec deux onglets distincts : Notifications et Contrôles rapides.
- Fenêtres avec titres et commandes familiers, sans supprimer les comportements XFCE utiles.
- Les raccourcis clavier doivent rester cohérents entre le bureau et les applications.

La disposition exacte du menu, du centre de notifications et des panneaux sera affinée dans leurs spécifications fonctionnelles respectives.

## 7. Mouvement et effets

- Transitions courtes et fonctionnelles ; aucune animation ne doit retarder une action.
- Transparence modérée, jamais au détriment de la lisibilité.
- Ombres légères et effets de survol discrets.
- Option globale de réduction des animations.
- Game Mode pourra réduire les effets non essentiels, sans modifier la résolution ni les paramètres d'affichage de manière risquée.

## 8. Accessibilité et personnalisation

Prévoir :
- thèmes sombre et clair ;
- réglage de taille du texte ;
- contraste renforcé ;
- curseurs et icônes alternatifs ;
- réduction ou désactivation des animations ;
- navigation complète au clavier et focus visible ;
- profils exportables de personnalisation.

Les réglages d'accessibilité doivent primer sur les préférences esthétiques du thème.

## 9. Performance

- Préférer les ressources locales légères.
- Éviter les flous et effets coûteux permanents.
- Ne pas imposer d'animation de fond ou de widgets gourmands.
- Prévoir un profil visuel allégé pour les machines modestes.
- Mesurer l'impact CPU, RAM et GPU avant d'activer un effet par défaut.

## 10. État et validation

**Déjà présent dans le prototype :** fond d'écran Phoenix, thème GTK Adwaita-dark, icônes Adwaita, barre XFCE compacte et premières couleurs Phoenix.

**Spécifié mais non finalisé :** palette complète du thème clair, tokens de composants, typographie détaillée, icônes Phoenix, animations et personnalisation unifiée.

**À tester :** contraste, lisibilité, rendu GTK/XFCE, densité sur 1366×768, consommation mémoire et comportement avec réduction des effets.

Aucun élément de cette spécification ne doit être considéré comme validé sur le matériel tant que l'ISO n'a pas été testée.
