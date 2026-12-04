# Phoenix OS

**Phoenix OS** est un projet de distribution Linux personnelle, basée sur Debian Stable, conçue pour un usage quotidien, le développement, les réseaux et télécommunications, ainsi que le jeu vidéo.

> **État du projet :** conception et préparation de l'architecture. Phoenix OS n'est pas encore une distribution installable.

## Objectifs

- Fournir un environnement moderne, personnalisable et léger.
- Préserver la compatibilité avec les composants Linux éprouvés.
- Proposer une expérience cohérente autour d'une interface XFCE fortement personnalisée.
- Faciliter le développement logiciel, l'apprentissage des réseaux et le jeu vidéo.
- Maintenir une architecture modulaire, testable et documentée.
- Préserver les systèmes existants lors d'une installation en dual boot.

## Plateforme cible initiale

Le premier matériel de référence est un ordinateur portable équipé de :

- Intel Core i5-1035G1 ;
- Intel UHD Graphics ;
- 8 Go de mémoire vive ;
- disque dur de 250 Go.

Ces caractéristiques servent de cible de conception et ne constituent pas une garantie de compatibilité ou de performances. Les composants matériels et les contraintes de stockage devront être vérifiés avant les essais réels.

## Fondations techniques envisagées

| Domaine | Choix de conception |
|---|---|
| Base | Debian Stable |
| Bureau | XFCE personnalisé |
| Session graphique initiale | X11 |
| Graphiques Intel | i915 et Mesa |
| Audio | PipeWire et WirePlumber |
| Réseau | NetworkManager |
| Init et services | systemd |
| Paquets | APT et intégration Flatpak |
| Construction ISO | Debian Live Build |
| Langages | Python, Rust et Bash |
| Interface | GTK, avec compatibilité à étudier selon les modules |
| Communication entre services | D-Bus |
| Autorisations privilégiées | Polkit |

Ces choix restent soumis à validation technique et à des prototypes.

## Fonctionnalités prévues

- Interface Phoenix : menu, barre des tâches, notifications et centre de contrôle.
- Gestionnaires système : paramètres, audio, réseau, périphériques et mises à jour.
- Personnalisation et accessibilité.
- Game Mode et Code Mode.
- Phoenix App Center.
- Gestion des sauvegardes et de la récupération.
- Recherche locale et outils système.
- Outils de développement et de réseaux/télécommunications.

### Outils logiciels envisagés

- **Réseaux :** Cisco Packet Tracer, GNS3, Wireshark et outils réseau Linux.
- **Développement web local :** Laragon à évaluer pour Linux, avec des solutions natives compatibles à proposer si nécessaire.
- **Développement :** VS Code, Git, Python, Node.js et autres outils selon les besoins.
- **Jeux :** Steam et solutions de compatibilité à tester.

La présence d'un outil dans cette liste signifie qu'il est prévu à l'étude, pas qu'il est déjà intégré ou officiellement compatible.

## Organisation du dépôt

```text
phoenix-os/
├── build/          # Construction de l'image système
├── config/         # Configuration générale
├── desktop/        # Bureau, thèmes et interface
├── services/       # Services système Phoenix
├── applications/  # Applications et gestionnaires Phoenix
├── scripts/        # Automatisation et maintenance
├── packages/       # Sélection et configuration des paquets
├── profiles/       # Profils d'utilisation
├── tests/          # Tests et validations
├── docs/           # Cahier des charges et documentation
├── tools/          # Outils internes de développement
├── .gitignore
└── README.md
```

## Principes de développement

1. Ne pas réinventer les composants Linux qui remplissent déjà correctement leur rôle.
2. Garder les modules indépendants et leurs interfaces documentées.
3. Ne pas exécuter d'action privilégiée sans autorisation explicite.
4. Tester les changements avant leur intégration.
5. Conserver des versions stables et une procédure de retour arrière.
6. Ne jamais effectuer d'opération destructive sur les partitions ou les données de l'utilisateur sans validation explicite.
7. Distinguer clairement les fonctionnalités implémentées, expérimentales et planifiées.

## Sécurité et données

Aucune clé, aucun mot de passe, jeton d'accès ou donnée personnelle ne doit être ajouté au dépôt. Les exemples de configuration doivent utiliser des valeurs fictives.

## Documentation

La documentation du projet sera regroupée dans `docs/`. Le cahier des charges et les décisions d'architecture devront être versionnés et mis à jour avec le code.

## Contribution

Le projet est actuellement en phase de conception. Les conventions de contribution, les règles de branches, les tests automatisés et le processus de publication seront définis avant le développement des composants système.

## Licence

La licence du projet n'est pas encore définie. Les licences des composants tiers devront être vérifiées avant toute redistribution.
