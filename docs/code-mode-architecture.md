# Phoenix Code Mode — architecture fonctionnelle

**Version :** 1.0  
**Statut :** spécification de conception ; aucune interface Code Mode n'est encore implémentée.  
**Cible initiale :** Debian 13 (prototype), XFCE/X11, GTK 4 et Python.

## 1. Objectif et périmètre

Phoenix Code Mode est le point d'entrée unifié des activités de programmation, d'administration technique et de réseaux/télécommunications.

Il orchestre les outils déjà installés, prépare des espaces de travail et expose leur état. Il ne remplace ni les IDE, ni les terminaux, ni Git, ni les outils réseau, ni Phoenix App Center.

Code Mode n'est pas :
- un nouvel IDE qui réimplémente VS Code ;
- un terminal simulé : les terminaux ouverts doivent être de vrais processus système ;
- un gestionnaire de paquets parallèle à Phoenix App Center ;
- un démon système permanent ;
- une garantie de compatibilité pour chaque logiciel listé.

## 2. Principes non négociables

1. **Démarrage à la demande :** aucun service ou processus Code Mode ne démarre avec la session. Seul le raccourci lance l'application.
2. **Noyau léger :** l'interface ne charge pas les outils, extensions, indexeurs ou environnements de développement tant que l'utilisateur ne les demande pas.
3. **Modularité :** chaque outil est décrit par un adaptateur indépendant et peut être absent sans empêcher l'ouverture de Code Mode.
4. **Pas de doublon :** installation, mise à jour et suppression passent par Phoenix App Center ou le gestionnaire natif concerné.
5. **Privilèges minimaux :** Code Mode fonctionne en utilisateur normal. Il ne lance pas de commande avec sudo et ne modifie pas silencieusement les politiques système.
6. **Transparence :** chaque outil indique s'il est installé, détecté, disponible, incompatible ou à vérifier.
7. **Réversibilité :** les changements de configuration sont sauvegardés et restaurables.
8. **Pas de promesse non testée :** une entrée de catalogue n'est pas une certification de compatibilité.

## 3. Architecture en couches

### 3.1 Interface

Application GTK 4, cohérente avec les autres prototypes Phoenix.

Écrans prévus :
- **Accueil :** projets récents, espaces de travail épinglés et outils favoris.
- **Projets :** ouverture d'un dossier, détection prudente du type de projet et actions associées.
- **Outils :** catalogue local filtrable par catégorie et état de disponibilité.
- **Espaces de travail :** modèles configurables pour développement, web, Python, Node.js, réseaux et 3D.
- **Paramètres :** préférences, dossiers par défaut, terminal préféré et raccourcis.

L'interface doit rester utilisable sur un écran de petite taille. Les tâches longues ne doivent pas bloquer la boucle GTK.

### 3.2 Noyau applicatif

Le noyau assure uniquement :
- chargement du catalogue local ;
- lecture des préférences utilisateur ;
- détection de disponibilité des outils à la demande ou lors d'un rafraîchissement explicite ;
- validation des chemins de projet ;
- préparation d'un espace de travail ;
- lancement d'un exécutable identifié avec arguments séparés ;
- collecte limitée du résultat et affichage des erreurs.

Le noyau ne conserve pas de processus en arrière-plan après fermeture de l'interface, sauf si un outil explicitement lancé par l'utilisateur continue son propre cycle de vie.

### 3.3 Adaptateurs d'outils

Chaque adaptateur déclare :
- identifiant stable et nom affiché ;
- catégorie et description ;
- exécutable(s) et méthode de détection ;
- arguments de lancement sûrs ;
- formats de projet pris en charge ;
- dépendances facultatives ;
- source d'installation ou documentation ;
- niveau de compatibilité validé ;
- éventuelles limites connues.

Les adaptateurs ne construisent jamais une commande shell à partir d'un nom de projet ou d'une saisie utilisateur. Utiliser un chemin d'exécutable validé et une liste d'arguments distincts. Les chemins de projet sont normalisés et validés.

### 3.4 Intégration système

- Applications graphiques : lancement via les entrées Desktop ou exécutables validés.
- Terminal : lancement d'un émulateur de terminal installé avec un répertoire de travail explicite.
- Git : utilisation de Git système, sans réimplémentation.
- Environnements : Python venv, Node.js et autres outils natifs, créés uniquement sur demande.
- Installation : délégation vers Phoenix App Center.
- Permissions : aucune élévation automatique ; toute opération nécessitant des droits doit utiliser le mécanisme système approprié et une confirmation distincte.

## 4. Catalogue initial

Les outils sont regroupés par usage. Les noms ci-dessous constituent le catalogue cible, pas une liste de paquets déjà intégrés.

| Domaine | Outils envisagés | Priorité |
|---|---|---|
| Éditeur | VS Code ; éditeur léger de secours à choisir | Haute |
| Terminal | Terminal XFCE ou autre émulateur validé | Haute |
| Langages | Python, Node.js, gestionnaires d'environnements | Haute |
| Versionnement | Git, interface Git facultative | Haute |
| Accès distant | OpenSSH client, SSH, SFTP | Haute |
| Réseaux | Wireshark, Nmap, outils IP/DNS | Haute |
| Laboratoires réseau | GNS3, Cisco Packet Tracer | Moyenne |
| Web local | Nginx/Apache, PHP, MariaDB ou PostgreSQL selon besoins | Moyenne |
| 3D | Blender | Moyenne |
| Conteneurs | Podman ou Docker, après décision et validation | À étudier |

Un outil indisponible doit rester visible avec une explication et un lien vers sa fiche dans App Center, si celle-ci existe. Code Mode ne télécharge ni n'installe de logiciel en silence.

## 5. Compatibilité des logiciels

### VS Code
Intégration comme éditeur externe. Détection de l'installation, ouverture d'un dossier et lancement facultatif d'un terminal dans le dossier du projet. Les extensions restent gérées par VS Code.

### Python et Node.js
Détection des versions et lancement d'environnements isolés. La création d'un environnement virtuel ou l'installation de dépendances doit être une action explicite. Aucun pip install ou npm install automatique à l'ouverture d'un dossier.

### GNS3
Intégration modulaire. Distinguer l'interface graphique, le serveur local et les éventuels composants de virtualisation. Détecter les prérequis ; ne pas activer de service ni modifier des groupes système automatiquement. Les appliances et images réseau ne sont pas fournies par Phoenix.

### Cisco Packet Tracer
Disponibilité et distribution dépendent des conditions de Cisco et de la version Linux proposée. Ne pas redistribuer le logiciel ni automatiser une connexion au compte Cisco. L'intégration ne sera déclarée compatible qu'après installation et test réel.

### Laragon
Laragon est principalement destiné à Windows et n'est pas considéré comme une application Linux native. Ne pas promettre son exécution via Wine. Proposer plutôt un espace Web local basé sur des composants Linux natifs, avec des fonctions comparables documentées ; garder Laragon comme cas de compatibilité expérimentale distinct.

### Blender
Lancement externe et ouverture de fichiers/projets. Ne pas charger Blender au démarrage de Code Mode.

## 6. Espaces de travail

Un espace de travail est une configuration déclarative, pas un environnement opaque.

Il peut contenir :
- un nom et une icône ;
- un dossier de projet ;
- une liste d'outils à proposer ;
- des commandes de démarrage explicites ;
- des variables d'environnement non secrètes ;
- des notes et liens de documentation.

Modèles initiaux :
- Développement général ;
- Python ;
- Node.js / Web ;
- Réseaux et télécommunications ;
- GNS3 / laboratoire ;
- 3D / Blender.

À l'ouverture, Code Mode affiche les actions disponibles. Il ne démarre pas automatiquement tous les services du modèle. Les commandes de démarrage doivent être validées par l'utilisateur avant la première exécution et rester modifiables.

Les secrets, jetons et mots de passe ne doivent jamais être stockés dans les fichiers d'espace de travail. Utiliser ultérieurement un gestionnaire de secrets dédié si nécessaire.

## 7. Performance et démarrage

- Aucun autostart Code Mode.
- Aucun indexeur global actif en permanence.
- Chargement différé des catégories et métadonnées.
- Détection des outils déclenchée à l'ouverture ou à la demande, avec cache court et invalidation explicite.
- Aucun scan récursif de tout le disque.
- Analyse de projet limitée au dossier sélectionné, avec exclusions configurables (.git, environnements virtuels, node_modules, caches et dossiers de build).
- Pas de lancement automatique de GNS3, Blender, serveurs web, conteneurs ou IDE.
- Les tâches externes peuvent être arrêtées par l'utilisateur ; Code Mode ne tue pas arbitrairement les processus de développement.

Les performances seront mesurées sur le matériel de référence. Les objectifs chiffrés ne seront fixés qu'après un prototype mesuré.

## 8. Confidentialité et sécurité

- Les projets restent locaux par défaut.
- Aucun téléversement ni télémétrie de projet.
- Ne jamais exécuter automatiquement les scripts trouvés dans un dépôt.
- Ne pas faire confiance aux fichiers de configuration d'un projet sans consentement.
- Ne pas afficher les secrets dans les journaux ou les notifications.
- Limiter l'accès aux dossiers choisis par l'utilisateur.
- Distinguer les outils réseau d'observation et les actions de modification ; les opérations réseau ne doivent être utilisées que sur des systèmes autorisés.
- Les commandes affichées doivent être compréhensibles et copiables, mais leur lancement doit rester explicite.

## 9. Structure logicielle cible

applications/phoenix-code-mode/
- main.py : point d'entrée et initialisation de l'interface.
- core/ : catalogue, préférences, validation et orchestration.
- adapters/ : adaptateurs indépendants pour les outils.
- workspaces/ : schémas et modèles d'espaces de travail.
- ui/ : vues GTK et composants visuels.
- tests/ : tests unitaires et d'intégration.
- README.md : installation, usage, limites et statut.

Le découpage exact pourra évoluer après le premier prototype ; éviter de créer des couches abstraites sans besoin réel.

## 10. Étapes de réalisation

1. **Prototype du noyau :** catalogue déclaratif, détection d'exécutables, validation de chemins et lancement sans shell.
2. **Interface minimale :** accueil, liste d'outils et ouverture d'un projet.
3. **Outils essentiels :** terminal, VS Code, Python, Node.js, Git et SSH.
4. **Espaces de travail :** modèles simples et commandes explicitement confirmées.
5. **Outils réseau :** Wireshark, Nmap, GNS3 et Packet Tracer selon compatibilité vérifiée.
6. **Web local et 3D :** alternatives natives à Laragon et intégration Blender.
7. **Optimisation et validation :** mesures mémoire/CPU, tests de session XFCE, raccourci et absence d'autostart.

## 11. Critères d'acceptation du premier prototype

- L'application s'ouvre même si aucun outil facultatif n'est installé.
- Un outil absent est signalé sans faire échouer l'interface.
- Un dossier de projet peut être sélectionné et ouvert dans un outil disponible.
- Les processus sont lancés sans shell et avec des arguments séparés.
- Aucun outil, serveur ou environnement n'est lancé sans action de l'utilisateur.
- La fermeture de Code Mode ne détruit pas les travaux ni les processus externes.
- Aucun service Code Mode n'est ajouté au démarrage de session.
- Les tests couvrent les chemins invalides, exécutables absents, erreurs de lancement et espaces de travail malformés.
- Le comportement est documenté et le statut reste « prototype » jusqu'aux essais réels.

## 12. Hors périmètre du premier prototype

- IDE propriétaire intégré ;
- terminal réimplémenté ;
- synchronisation cloud des projets ;
- exécution automatique de tâches de dépôt ;
- gestionnaire de paquets indépendant ;
- conteneurs ou machines virtuelles lancés automatiquement ;
- promesse de compatibilité universelle des logiciels Windows.
