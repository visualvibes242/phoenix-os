# Phoenix Code Mode

**Statut :** planifié — spécification d'architecture disponible, code applicatif non commencé.

Phoenix Code Mode sera le point d'entrée modulaire des outils de programmation et de réseaux/télécommunications de Phoenix OS.

## Principes

- Démarrage à la demande uniquement ; aucun autostart ni service permanent.
- Interface légère qui lance les applications existantes au lieu de les réimplémenter.
- Adaptateurs indépendants pour chaque outil.
- Installation et mises à jour déléguées à Phoenix App Center.
- Aucune commande de projet exécutée automatiquement.
- Aucun privilège administrateur automatique.
- Les outils absents ou incompatibles ne doivent pas empêcher le lancement de Code Mode.

## Outils envisagés

VS Code, terminal, Python, Node.js, Git, SSH/SFTP, Wireshark, Nmap, GNS3, Cisco Packet Tracer et Blender.

Laragon n'est pas considéré comme natif Linux. Une pile Web locale basée sur des composants Linux sera étudiée comme alternative ; toute compatibilité Wine restera expérimentale.

## Documentation

Voir l'architecture fonctionnelle (../../docs/code-mode-architecture.md) pour les couches, adaptateurs, espaces de travail, exigences de performance, sécurité et étapes de réalisation.

Aucune de ces intégrations n'est encore déclarée fonctionnelle. Chaque outil devra être testé sur la version Debian retenue avant d'être annoncé comme compatible.
