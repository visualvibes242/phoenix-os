# Phoenix Code Mode

**Statut :** noyau et interface GTK4 du premier prototype implémentés ; prototype non encore validé dans une session graphique Debian/XFCE.

Phoenix Code Mode est le point d'entrée modulaire des outils de programmation et de réseaux/télécommunications de Phoenix OS.

## Prototype actuel

- Interface GTK4 avec navigation Vue d'ensemble / Projets / Outils.
- Sélection d'un dossier de projet.
- Catalogue local avec détection de la présence des exécutables.
- Lancement explicite de VS Code, terminal, Wireshark, GNS3, Cisco Packet Tracer et Blender lorsqu'ils sont détectés.
- Python, Node.js, Git, SSH et Nmap apparaissent comme outils en ligne de commande ; leur orchestration spécialisée viendra plus tard.
- Les programmes sont lancés avec des arguments séparés, sans shell.
- Aucun indexeur, serveur, IDE ou service Code Mode ne démarre avec la session.

## Outils envisagés

VS Code, terminal, Python, Node.js, Git, SSH/SFTP, Wireshark, Nmap, GNS3, Cisco Packet Tracer et Blender.

Laragon n'est pas considéré comme natif Linux. Une pile Web locale basée sur des composants Linux sera étudiée comme alternative ; toute compatibilité Wine restera expérimentale.

## Lancer le prototype

Dans un environnement Debian avec GTK4 et PyGObject installés, depuis la racine du dépôt :

~~~bash
python3 applications/phoenix-code-mode/main.py
~~~

Dépendances d'exécution : Python 3, PyGObject (python3-gi) et GTK 4 (gir1.2-gtk-4.0). Aucun paquet Python tiers n'est requis par le noyau.

## Limites connues

- Les espaces de travail ne sont pas encore persistés ni exécutés.
- Pas encore de gestion des projets récents, de recherche, ni de terminal intégré.
- Les commandes CLI spécialisées (Python, Node.js, Git, SSH, Nmap) ne sont pas encore orchestrées par l'interface.
- La détection par nom d'exécutable ne certifie pas la compatibilité complète d'un outil.
- GNS3 et Packet Tracer nécessitent des prérequis distincts ; leur présence dans PATH ne valide pas leur fonctionnement.
- Aucun test de l'interface GTK, du raccourci XFCE ou du lancement réel d'application n'a été effectué dans une session graphique. Ces vérifications restent nécessaires dans la VM avant intégration à l'image Live.

Voir [l'architecture fonctionnelle](../../docs/code-mode-architecture.md) pour les principes, les adaptateurs, les espaces de travail, la sécurité et les étapes de réalisation.
