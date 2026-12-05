# ADR 0004 — Contrôle de luminosité dans la session utilisateur

- **Statut :** accepté pour le prototype
- **Date :** 2026-12-05

## Contexte

Phoenix Control Center détecte déjà les périphériques de rétroéclairage dans /sys/class/backlight, mais la lecture ne garantit pas que l'utilisateur connecté puisse modifier leur valeur. Un service privilégié généraliste augmenterait inutilement la surface d'attaque.

## Décision

- Utiliser brightnessctl depuis la session de l'utilisateur, sans sudo, shell ni helper privilégié Phoenix.
- Inclure brightnessctl et brightness-udev dans l'image Live.
- N'activer le contrôle que si le périphérique est présent, que son fichier brightness est accessible en écriture par l'utilisateur courant et que brightnessctl est disponible.
- Revalider le périphérique et les permissions juste avant chaque action.
- Demander une action explicite avec le bouton **Apply brightness** ; ne pas appliquer chaque mouvement du curseur.
- Limiter le prototype à 5–100 % pour réduire le risque d'écran accidentellement noir.
- Après l'action, relire la valeur réelle depuis sysfs.
- Si les permissions ne sont pas disponibles, afficher un état en lecture seule et ne pas tenter d'escalade.

## Conséquences et limites

- Les permissions udev varient selon le matériel et la session. Le contrôle peut rester désactivé même si le périphérique est détecté.
- Une VM peut vérifier l'interface et les erreurs, mais pas la réponse du rétroéclairage physique.
- Le contrôle ne règle pas la luminosité logicielle d'un écran externe DDC/CI ; ce cas nécessitera une conception séparée.
- La fonctionnalité reste expérimentale jusqu'aux essais sur ISO et sur matériel réel.
