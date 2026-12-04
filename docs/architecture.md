# Architecture de Phoenix OS

**Statut :** proposition de référence, à valider par prototypes.

## 1. Principe général

Phoenix OS est organisé en couches. Les composants Linux existants assurent les fonctions fondamentales ; les modules Phoenix les configurent, les orchestrent et proposent une interface cohérente.

## 2. Couches

1. **Interface** — bureau, menu, paramètres, notifications et applications graphiques.
2. **Applications Phoenix** — App Center, Game Mode, Code Mode, gestionnaires et outils.
3. **Services Phoenix** — session, configuration, matériel, applications et sécurité.
4. **Base Linux** — Debian, systemd, XFCE, APT, NetworkManager, PipeWire, D-Bus et Polkit.
5. **Matériel** — processeur, GPU, stockage, réseau, audio, écran et périphériques.

## 3. Communication et privilèges

- D-Bus est le mécanisme privilégié pour la communication entre services locaux.
- Polkit est utilisé pour autoriser les opérations nécessitant des privilèges.
- Les applications graphiques ne doivent pas exécuter directement des commandes administrateur arbitraires.
- Les services exposent des interfaces limitées, documentées et validées.

## 4. Modularité

Chaque module doit préciser :
- sa responsabilité et ce qu'il ne fait pas ;
- ses interfaces publiques ;
- ses dépendances ;
- ses permissions ;
- ses paramètres ;
- ses tests ;
- son comportement en cas d'échec et sa procédure de retour arrière.

Les applications ne doivent pas accéder directement aux bases de données internes d'autres modules. Les échanges passent par des interfaces définies.

## 5. Organisation du dépôt

- `build/` : construction de l'image et profils de build.
- `config/` : configurations par défaut et valeurs de référence.
- `desktop/` : thèmes, panneaux, session et éléments du bureau.
- `services/` : services système Phoenix.
- `applications/` : applications et interfaces Phoenix.
- `scripts/` : automatisation et maintenance.
- `packages/` : listes de paquets, métadonnées et intégration.
- `profiles/` : profils Gaming, Development et usage général.
- `tests/` : tests unitaires, intégration et validation ISO.
- `docs/` : exigences, architecture, décisions et guides.
- `tools/` : outils internes de développement.

## 6. Sécurité et robustesse

- Privilèges minimaux.
- Validation des entrées et des chemins de fichiers.
- Opérations destructives soumises à confirmation explicite.
- Journaux sans secrets ni données personnelles inutiles.
- Gestion des erreurs et timeouts.
- Tests sur machine virtuelle avant matériel réel lorsque possible.

## 7. Découpage d'implémentation

Les premiers prototypes doivent valider le démarrage Live, l'installation Debian, la session XFCE, le réseau, l'audio, les pilotes graphiques et les mécanismes de mise à jour. Les interfaces Phoenix plus complexes viendront ensuite.
