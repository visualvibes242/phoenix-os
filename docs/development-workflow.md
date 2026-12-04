# Flux de développement

## Branches

- `main` : branche de référence, conservée dans un état cohérent.
- `feature/*` : nouvelles fonctionnalités.
- `fix/*` : corrections.
- `docs/*` : documentation.
- `test/*` : infrastructure et cas de test.

## Cycle d'un changement

1. Décrire le besoin et les critères d'acceptation.
2. Vérifier les décisions existantes et les dépendances.
3. Créer une branche ciblée depuis `main`.
4. Implémenter un changement limité.
5. Lancer les tests adaptés et consigner le résultat.
6. Mettre à jour la documentation.
7. Soumettre une Pull Request.
8. Intégrer après revue et validation.

## Niveaux de maturité

- **Planifié** : décrit, pas de code.
- **Prototype** : preuve de faisabilité, non destinée à l'usage quotidien.
- **Expérimental** : utilisable pour tests, limites connues.
- **Stable** : tests et critères d'acceptation satisfaits.

## Versions et retour arrière

Les versions de Phoenix devront suivre une convention documentée avant les premières images publiques. Les composants système doivent être versionnés et testés ensemble. Toute mise à jour importante doit avoir une stratégie de restauration.

## Tests

La stratégie comprendra progressivement :
- tests unitaires ;
- tests d'intégration des services ;
- validation des paquets et dépendances ;
- tests de démarrage et d'installation en VM ;
- tests matériels ciblés ;
- tests de non-régression et de restauration.

Aucun seuil de couverture arbitraire n'est fixé avant la création des premiers modules.
