# Contribuer à Phoenix OS

Merci de ton intérêt pour Phoenix OS. Le projet est actuellement en phase de conception et de fondation technique.

## Avant de contribuer

- Lis le [cahier des charges](docs/requirements.md).
- Consulte l'[architecture](docs/architecture.md) et la [pile technique](docs/technology-stack.md).
- Vérifie les problèmes ouverts avant de commencer un travail.
- Pour une modification importante, ouvre d'abord une discussion ou une issue afin de valider l'approche.

## Flux de travail

1. Pars de la branche `main`, qui doit rester aussi stable que possible.
2. Crée une branche descriptive : `feature/nom`, `fix/nom`, `docs/nom` ou `test/nom`.
3. Fais des changements ciblés et documente les décisions utiles.
4. Lance les tests et vérifications pertinents.
5. Ouvre une Pull Request décrivant le besoin, la solution, les tests effectués et les limites connues.

## Principes

- Pas de secrets, jetons, mots de passe, journaux personnels ou données privées dans Git.
- Pas de commandes destructives ou de changements de partition sans procédure de sécurité et validation explicite.
- Ne présente pas une fonctionnalité planifiée comme déjà implémentée.
- Préfère les composants Debian/Linux maintenus plutôt que de réinventer leur rôle.
- Toute dépendance ajoutée doit avoir une justification et une licence compatible à vérifier.

## État des conventions

Les outils obligatoires, seuils de couverture et règles de revue seront précisés avec la mise en place de l'intégration continue.
