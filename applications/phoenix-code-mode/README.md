# Phoenix Code Mode

**Statut :** noyau et interface GTK4 du premier prototype implémentés ; prototype non encore validé dans une session graphique Debian/XFCE.

Phoenix Code Mode est le point d'entrée modulaire des outils de programmation et de réseaux/télécommunications de Phoenix OS.

## Prototype actuel

- Interface GTK4 avec navigation Vue d'ensemble / Projets / Outils.
- Historique local des 15 derniers projets, triés par dernière ouverture, avec mémorisation du profil choisi.
- Six profils intégrés : développement général, Python, Web/Node.js, réseaux-télécommunications, laboratoire GNS3 et création 3D.
- Création, modification et suppression de profils personnalisés depuis l'interface, avec choix des outils du catalogue et validation des identifiants. Jusqu'à 30 profils personnalisés sont pris en charge.
- Exportation et importation JSON des profils personnalisés et de leurs réglages d'outils depuis l'interface ; validation du format, des outils et des identifiants, confirmation explicite, refus de tout conflit et aucune substitution des données existantes.
- Chaque profil affiche uniquement ses outils requis, leur disponibilité locale et les actions d'ouverture compatibles ; choisir un profil ne lance aucun programme.
- Chaque profil peut conserver des réglages distincts par outil graphique : arguments supplémentaires et dossier de travail personnalisé, avec validation avant enregistrement et lancement sans shell.
- Les réglages d'outils sont stockés séparément dans `tool-settings.json`, localement et avec permissions `0600` ; vider les deux champs rétablit le comportement par défaut. Les exports de profils incluent désormais les réglages associés ; les chemins de travail sont transférés tels quels et peuvent nécessiter une adaptation sur une autre machine.
- Sélection d'un dossier de projet et analyse locale à la demande.
- Vérification des versions Python, Node.js et npm, des manifestes, environnements virtuels et fichiers de verrouillage ; inspection des noms uniquement, sans exécuter de code du projet.
- Préparations explicites après confirmation : création de `.venv`, installation de `requirements.txt` dans cet environnement avec `--only-binary=:all:`, et `npm ci --ignore-scripts` si `package-lock.json` existe.
- Annulation par terminaison du processus, suivi de l'état et code de sortie ; une annulation n'efface pas automatiquement les fichiers ou paquets déjà créés.
- Journal local par opération dans `$XDG_STATE_HOME/phoenix-code-mode/logs` (ou `~/.local/state/...`), avec permissions restrictives lorsque le système de fichiers les prend en charge.
- Détection superficielle des marqueurs Python, Web/Node.js, Git, conteneurs, GNS3 et Blender à la racine du projet.
- Suggestions d'outils associées avec vérification de leur présence ; aucune commande, installation ou modification n'est effectuée.
- Catalogue local avec détection de la présence des exécutables.
- Lancement explicite de VS Code, terminal, Wireshark, GNS3, Cisco Packet Tracer et Blender lorsqu'ils sont détectés.
- Python, Node.js, Git, SSH et Nmap apparaissent comme outils en ligne de commande ; leur orchestration spécialisée viendra plus tard.
- Les programmes sont lancés avec des arguments séparés, sans shell.
- Historique des projets stocké dans `project-history.json` sous `$XDG_STATE_HOME/phoenix-code-mode` (ou `~/.local/state/...`), avec écriture atomique et permissions restrictives ; seules les chemins, noms de dossiers, dates et identifiants de profil sont conservés.
- Définitions des profils personnalisés stockées dans `workspaces.json` sous `$XDG_CONFIG_HOME/phoenix-code-mode` (ou `~/.config/...`), en écriture atomique et permissions `0600`. Les profils intégrés ne sont pas modifiables ni supprimables. Les fichiers exportés sont des JSON autonomes ; ils ne contiennent ni projets ni chemins personnels.
- Actions sur l'historique : reprendre un projet sans lancer d'outil, retirer une entrée sans supprimer le dossier, exclure un dossier et ses sous-dossiers, puis réautoriser un dossier.
- Un historique corrompu ou de version inconnue est signalé et conservé sans réécriture automatique.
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

- Le profil sélectionné est mémorisé par projet dans l'historique local ; il ne provoque pas de lancement automatique des outils. Les profils personnalisés ne synchronisent pas leurs définitions entre machines automatiquement ; l'export/import permet un transfert manuel.
- Les opérations de préparation modifient le projet ou téléchargent des paquets uniquement après confirmation. Les dépendances Python sont limitées aux distributions binaires ; cela peut faire échouer certains paquets sans roue précompilée. Les scripts lifecycle npm sont désactivés, mais l'installation Node.js contacte le registre et ajoute `node_modules`.
- L'annulation envoie un signal de terminaison au processus ; elle ne garantit pas l'annulation atomique et ne restaure pas automatiquement l'état antérieur. Examiner le journal et le dossier du projet après une interruption.
- Les journaux peuvent contenir des chemins et sorties d'outils ; ils sont stockés localement avec des permissions restrictives et ne sont pas transmis.
- Pas encore de recherche dans les projets ni de terminal intégré.
- L'analyse de projet ne lit que les noms des entrées immédiates. La vérification d'environnement lit aussi les versions des exécutables locaux, mais ne lit pas le contenu des manifestes, ne parcourt pas les sous-dossiers et ne valide pas la compatibilité des dépendances.
- Les commandes CLI spécialisées (Python, Node.js, Git, SSH, Nmap) ne sont pas encore orchestrées par l'interface.
- La détection par nom d'exécutable ne certifie pas la compatibilité complète d'un outil.
- GNS3 et Packet Tracer nécessitent des prérequis distincts ; leur présence dans PATH ne valide pas leur fonctionnement.
- Aucun test de l'interface GTK, du raccourci XFCE ou du lancement réel d'application n'a été effectué dans une session graphique. Ces vérifications restent nécessaires dans la VM avant intégration à l'image Live.

Voir [l'architecture fonctionnelle](../../docs/code-mode-architecture.md) pour les principes, les adaptateurs, les espaces de travail, la sécurité et les étapes de réalisation.
