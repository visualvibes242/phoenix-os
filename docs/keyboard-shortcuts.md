# Phoenix OS — raccourcis clavier

**Statut :** spécification fonctionnelle v1  
**Cible initiale :** XFCE sous X11  
**État :** conventions proposées ; intégration et conflits à valider dans l'ISO.

## 1. Principes

- Les raccourcis doivent être cohérents, mémorisables et configurables.
- Les raccourcis Phoenix utilisent principalement la touche Super (touche Windows).
- Les raccourcis standards Linux/XFCE et ceux des applications doivent rester utilisables.
- Une combinaison ne doit avoir qu'une seule action globale par défaut.
- Les raccourcis indisponibles ne doivent pas être enregistrés comme s'ils fonctionnaient.
- Toute action sensible doit conserver ses confirmations et autorisations habituelles.
- L'utilisateur pourra modifier, désactiver et restaurer les raccourcis Phoenix depuis Phoenix Settings.
- Détecter les conflits avant d'appliquer un profil ; ne pas écraser silencieusement les réglages personnels.

## 2. Raccourcis Phoenix principaux

| Combinaison | Action prévue | État / dépendance |
|---|---|---|
| `Super` | Ouvrir le menu Phoenix | À intégrer au menu Whisker puis au menu Phoenix |
| `Super + E` | Ouvrir le gestionnaire de fichiers | Thunar |
| `Super + D` | Afficher/masquer le bureau | Action native XFCE/Xfwm4 |
| `Super + L` | Verrouiller la session | Verrouilleur de session disponible |
| `Super + I` | Ouvrir Phoenix Settings | Application Phoenix à développer |
| `Super + F` | Ouvrir Phoenix Search | Recherche globale à développer |
| `Super + R` | Ouvrir le lanceur d'applications | Lanceur XFCE |
| `Super + G` | Ouvrir Game Mode | Module à développer |
| `Super + C` | Ouvrir Phoenix Code Mode | Module à développer ; lancement à la demande, sans service permanent |
| `Super + Shift + S` | Lancer la capture d'écran | XFCE Screenshooter ; mode exact à confirmer |
| `Ctrl + Shift + Esc` | Ouvrir le moniteur système | Dépend de l'application retenue |
| `Alt + Tab` | Basculer entre les fenêtres | Comportement XFCE |
| `Super + Tab` | Vue des fenêtres et espaces de travail | À développer ; ne pas détourner avant disponibilité |
| `Super + ↑` | Maximiser la fenêtre | À configurer dans Xfwm4 |
| `Super + ↓` | Restaurer/réduire la fenêtre | À configurer et tester |
| `Super + ←` | Placer la fenêtre sur la moitié gauche | Tiling Xfwm4 |
| `Super + →` | Placer la fenêtre sur la moitié droite | Tiling Xfwm4 |
| `Super + V` | Historique du presse-papiers | En attente d'un gestionnaire d'historique et d'un contrôle de confidentialité |
| `Super + ;` | Panneau emoji et symboles | Réservé ; dépend d'un composant adapté |

`Super` désigne la touche portant généralement le logo Windows. Sur certains claviers, elle peut être absente ou remappée.

## 3. Raccourcis matériels et multimédias

Les touches de volume, muet, luminosité, lecture/pause et piste précédente/suivante doivent conserver leur comportement matériel lorsqu'elles sont présentes. Phoenix ne doit pas leur attribuer une seconde action concurrente.

Les touches Fn dépendent du firmware et du clavier. Leur fonctionnement doit être observé sur la machine cible avant de proposer un remappage.

## 4. Règles de priorité et conflits

Ordre de priorité :
1. combinaison réservée au système ou à l'accessibilité ;
2. raccourci global Phoenix activé ;
3. raccourci du bureau XFCE ;
4. raccourci de l'application au premier plan.

Cette priorité ne doit pas permettre à Phoenix de capturer arbitrairement toutes les combinaisons. Les raccourcis utilisés par les applications en plein écran ou les jeux doivent être vérifiés. Game Mode ne doit pas bloquer les touches système essentielles, le verrouillage ou les fonctions d'accessibilité.

Les raccourcis non encore implémentés (`Super + I`, `Super + F`, `Super + G`, `Super + C`, `Super + Tab`, presse-papiers et emoji) sont des réservations de conception, pas des fonctions disponibles.

## 5. Configuration et restauration

Phoenix Settings devra proposer :
- liste filtrable des raccourcis ;
- recherche par action ou combinaison ;
- édition au clavier ;
- désactivation individuelle ;
- détection et explication des conflits ;
- restauration des valeurs Phoenix par défaut ;
- export/import du profil de raccourcis.

La restauration des valeurs par défaut ne doit pas effacer les raccourcis personnalisés sans confirmation.

## 6. Implémentation XFCE

Le prototype initial utilisera le mécanisme natif de raccourcis XFCE/Xfconf, notamment le canal `xfce4-keyboard-shortcuts`, plutôt qu'un démon global Phoenix supplémentaire.

Les commandes lancées doivent pointer vers des exécutables identifiés et installés. Éviter les chaînes shell construites à partir de saisies utilisateur. Les actions système privilégiées doivent passer par leurs API et autorisations normales.

Les fichiers de configuration par défaut seront livrés dans le profil utilisateur initial. Une future application de configuration devra appliquer les changements de manière réversible et sauvegarder les valeurs antérieures.

## 7. Validation

Avant activation par défaut :
- vérifier que chaque combinaison est libre ou gérer explicitement le conflit ;
- vérifier les actions sur une session XFCE/Xfwm4 propre ;
- vérifier clavier AZERTY et QWERTY ;
- tester les fenêtres maximisées, multi-écrans et plein écran ;
- vérifier les jeux, raccourcis d'accessibilité et touches multimédias ;
- vérifier que la déconnexion et le redémarrage ne perdent pas les réglages ;
- tester la restauration après une configuration invalide.

Aucun raccourci marqué « à développer » ne doit être présenté comme opérationnel avant son implémentation et son test.