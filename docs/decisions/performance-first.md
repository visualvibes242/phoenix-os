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
