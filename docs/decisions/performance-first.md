# Décision — performance d'abord

- Statut : accepté pour le prototype
- Cible initiale : Debian 13 Trixie amd64, XFCE/X11
- Priorité : fluidité et sobriété sur les machines modestes, avant la quantité de logiciels préinstallés

## Principes non négociables

1. Le système de base ne démarre que les services nécessaires au démarrage, à la session, au matériel détecté et aux fonctions effectivement proposées.
2. Aucun service ne doit être ajouté « au cas où ». Chaque service ajouté doit avoir une fonction identifiée, une dépendance réelle et un scénario de test.
3. Les applications lourdes et leurs runtimes ne doivent pas être lancés automatiquement à l'ouverture de session.
4. Les composants optionnels sont installés à la demande, sans maintenir un démon de catalogue ou de mise à jour Phoenix en arrière-plan.
5. Les réglages de performance restent réversibles et conservateurs. Ne pas désactiver globalement des mécanismes de sécurité, de journalisation, de gestion thermique, de mémoire ou de stockage pour gagner un temps de démarrage hypothétique.
6. Ne jamais annoncer de gain chiffré sans mesure reproductible sur une machine identifiée.

## Politique des applications de jeu

- Steam, Lutris et Heroic ne sont pas des dépendances du bureau de base.
- Lutris est le premier lanceur généraliste proposé en installation facultative.
- Heroic est un complément facultatif pour les bibliothèques Epic Games, GOG et Amazon.
- Phoenix Gaming Hub doit détecter les lanceurs déjà installés et proposer leur ouverture ou leur installation explicite. Il ne doit pas les démarrer en arrière-plan.
- Les composants Wine/Proton, runners, couches de compatibilité et outils de diagnostic sont installés uniquement selon les besoins. Leur taille disque et leurs dépendances doivent être affichées avant installation lorsque c'est possible.
- La compatibilité reste dépendante de chaque jeu, de ses protections et de son matériel ; aucun support universel n'est promis.

## Politique de démarrage et de session

- Conserver NetworkManager, D-Bus, polkit, le gestionnaire de session, le son et les composants requis par le matériel.
- Ne pas ajouter de préchargement agressif sur la cible HDD : il peut déplacer le coût vers les E/S et dégrader la réactivité.
- Ne pas lancer de scan complet des bibliothèques de jeux, de recherche de mises à jour ou d'indexation lourde à chaque connexion.
- Les tâches périodiques doivent être déclenchées à la demande ou espacées, et ne jamais monopoliser les ressources pendant une session de jeu.
- Préserver les protections thermiques, le swap/zram géré de façon mesurée, les journaux et les mécanismes de récupération.

## Politique du Gaming Mode — priorité au jeu

Quand un jeu est réellement détecté et suivi, Gaming Mode doit passer d'un simple profil de lancement à une session temporaire de priorité aux ressources du jeu.

### CPU et limites de puissance

- Détecter le pilote CPUFreq actif, les gouverneurs disponibles, les politiques par cœur, les interfaces Intel HWP/EPP ou AMD équivalentes, ainsi que les profils de plateforme exposés par le firmware.
- Demander une politique orientée performances uniquement sur les interfaces réellement prises en charge. Ne pas supposer que le gouverneur `performance` existe ni qu'il signifie la même chose sur tous les pilotes.
- Sur Intel HWP, utiliser l'indication EPP la plus orientée performances uniquement si l'interface est présente, comprise et modifiable. Ne jamais écrire des limites de fréquence ou de puissance arbitraires.
- Ne pas confondre fréquence Turbo maximale annoncée, fréquence soutenable sur tous les cœurs et fréquence réellement obtenue. Le firmware, les limites PL1/PL2, le refroidissement, l'alimentation et la température peuvent limiter la puissance même si l'OS demande les performances maximales.
- Ne jamais désactiver les protections thermiques, les limites électriques du fabricant ou les mécanismes de sécurité. Si une limite firmware/thermique est active, l'afficher comme contrainte plutôt que tenter de la contourner.

### Mémoire et tâches concurrentes

- Donner au jeu une priorité CPU et E/S modérée et réversible lorsque le système le permet. Éviter les priorités temps réel, les valeurs nice extrêmes et l'affinité CPU forcée par défaut.
- Réduire ou suspendre uniquement les tâches Phoenix non essentielles, identifiées et explicitement conçues pour être différées (indexation, scans de bibliothèque, maintenance non urgente).
- Ne jamais tuer arbitrairement le bureau, le serveur audio, le réseau, les pilotes, les services système ou les processus d'autres applications.
- Préserver la mémoire disponible pour le jeu et ses caches. Ne pas vider systématiquement les caches Linux : la mémoire utilisée pour le cache est récupérable et son éviction peut augmenter les accès disque.
- Détecter la pression mémoire et l'activité swap/zram. Avertir en cas de saturation ; ne pas désactiver le swap ni imposer une taille zram sans mesure.
- Les priorités et limites appliquées doivent être proportionnées au nombre de cœurs, à la RAM et aux capacités détectées.

### GPU et stockage

- Détecter le GPU et le pilote. N'appliquer un profil GPU que si une interface officielle et réversible existe pour ce matériel ; aucune écriture générique de fréquence ou aucun overclocking automatique.
- Sur Intel UHD/Mesa, privilégier les pilotes et bibliothèques adaptés, la stabilité Vulkan/OpenGL et les caches normaux. Ne pas promettre un réglage de fréquence GPU si le pilote ne l'expose pas.
- Donner une priorité E/S raisonnable au jeu lors des chargements, sans affamer le système ni les autres processus nécessaires.
- Éviter toute optimisation qui augmente les écritures disque de façon disproportionnée, en particulier sur un HDD.

### Cycle de vie et restauration

- Capturer l'état initial avant chaque modification, appliquer seulement les réglages pris en charge, vérifier chaque changement et restaurer à la fin de la session.
- Si un autre composant modifie une valeur pendant la session, ne pas écraser son changement lors de la restauration ; signaler le conflit et conserver une récupération sûre.
- La priorité aux ressources ne doit être activée qu'après identification du jeu, pas simplement à l'ouverture du lanceur.
- En cas de température critique, pression mémoire sévère, erreur d'interface ou perte de capacité de restauration, abandonner les optimisations risquées et revenir à un état sûr.
- Le tableau de bord doit distinguer les optimisations réellement appliquées, celles indisponibles et les contraintes matérielles/firmware détectées.

### Portée actuelle

Le prototype actuel sait appliquer et restaurer de manière prudente un gouverneur CPUFreq après confirmation. Les réglages EPP/HWP, profils de plateforme, priorités de processus/E/S, politique mémoire et contrôle GPU décrits ci-dessus sont des objectifs à implémenter et tester séparément ; ils ne doivent pas être présentés comme déjà opérationnels.

## Validation obligatoire

Avant de qualifier Phoenix OS de rapide ou optimisé, relever sur une même configuration :

- temps entre le lancement du démarrage et l'écran de connexion ;
- temps entre l'ouverture de session et un bureau utilisable ;
- mémoire utilisée après stabilisation de la session, sans application utilisateur ;
- nombre de processus et services actifs ;
- activité disque et temps d'attente pendant les 60 premières secondes ;
- comportement en charge avec Gaming Mode, puis retour à l'état normal.

Les mesures doivent préciser la machine, le stockage, la mémoire, le pilote graphique, la version de l'image et les conditions du test. Comparer au minimum une session froide et une session déjà démarrée. Une VM valide les fonctions logicielles, mais ne remplace pas les mesures sur le portable réel.

## Conséquence pour le premier ISO

Le premier ISO reste un environnement Live de validation, sans installateur. Les listes de paquets doivent rester séparées par rôle (base, bureau, matériel). Les lanceurs de jeux et leurs dépendances ne sont pas ajoutés à l'image de base tant que leur intégration à la demande n'est pas implémentée et testée.
