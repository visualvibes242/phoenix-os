# Plan de validation — prototype Live 0.1

**État initial :** non testé. Ce document sert à consigner les résultats du premier build et des essais.

## A. Construction

- [ ] Environnement Debian 13 amd64 préparé.
- [ ] Paquets de construction installés.
- [ ] Configuration Live Build générée.
- [ ] Résolution des dépendances APT sans erreur.
- [ ] Image ISO créée.
- [ ] Empreinte SHA-256 calculée et conservée.
- [ ] Taille de l'image consignée.

## B. Machine virtuelle

- [ ] L'ISO démarre en BIOS/UEFI virtuel selon les scénarios.
- [ ] Le système atteint l'écran de connexion.
- [ ] La session XFCE démarre automatiquement dans le compte Live.
- [ ] Le fond d'écran Phoenix s'affiche correctement.
- [ ] Le thème sombre et les icônes Adwaita sont chargés.
- [ ] La barre Phoenix apparaît en bas, avec une largeur et un centrage corrects.
- [ ] Le bouton du menu affiche le nom et l'icône Phoenix.
- [ ] Le menu Whisker s'ouvre sans erreur.
- [ ] La recherche trouve une application par son nom et sa description.
- [ ] Les catégories d'applications sont visibles et navigables.
- [ ] Les trois favoris initiaux (fichiers, terminal, paramètres) sont présents et s'ouvrent.
- [ ] Un favori peut être ajouté, déplacé et retiré.
- [ ] Les commandes de paramètres, verrouillage et déconnexion fonctionnent.
- [ ] Les fenêtres ouvertes apparaissent dans la liste des tâches sous forme d'icônes.
- [ ] La zone de notification et l'horloge sont visibles et fonctionnelles.
- [ ] La barre ne masque pas les fenêtres et reste utilisable à différentes résolutions.
- [ ] Le clavier, la souris et le bureau restent utilisables après ouverture automatique.
- [ ] Clavier et souris fonctionnent.
- [ ] Réseau virtuel fonctionnel.
- [ ] Audio virtuel fonctionnel.
- [ ] Arrêt et redémarrage corrects.
- [ ] Aucun accès à un disque hôte n'est demandé.

## C. Machine virtuelle — comportement et stabilité

- [ ] Vérifier les journaux XFCE et LightDM.
- [ ] Vérifier l'absence de plugins manquants dans la barre.
- [ ] Vérifier que la configuration de /etc/skel est bien appliquée au compte Live.
- [ ] Vérifier que le fichier de configuration Whisker est bien chargé.
- [ ] Vérifier le comportement après fermeture puis réouverture de session.
- [ ] Vérifier le comportement avec une résolution 1366×768.

## D. Matériel cible — uniquement après validation en VM

- [ ] Identifier précisément CPU, GPU, Wi-Fi, Bluetooth et contrôleurs.
- [ ] Confirmer le pilote Intel i915 et le rendu Mesa.
- [ ] Vérifier l'accélération matérielle et Vulkan si disponible.
- [ ] Tester Wi-Fi et Bluetooth.
- [ ] Tester haut-parleurs, casque, microphone et réglage du volume.
- [ ] Vérifier pavé tactile et gestes disponibles.
- [ ] Vérifier webcam, USB, veille et reprise.
- [ ] Examiner températures et capteurs disponibles.
- [ ] Vérifier la lisibilité sur la zone visible de l'écran.

## E. Mesures

Consigner :
- mémoire utilisée après stabilisation ;
- temps entre le démarrage et l'écran de connexion ;
- espace occupé par l'ISO ;
- périphériques non reconnus ;
- erreurs des journaux système ;
- comportement thermique et réactivité sur HDD si test matériel autorisé.

## F. Règles de sécurité

- Le prototype 0.1 est une session Live, pas un installateur.
- Ne pas lancer d'installation sur le disque interne.
- Ne pas modifier les partitions Windows.
- Ne pas écrire sur les volumes NTFS de l'utilisateur.
- Toute étape d'installation future devra avoir son propre plan de validation et une approbation explicite.

## Rapport de test

Pour chaque essai, noter la date, la version de l'ISO, l'environnement (VM ou matériel), le résultat (réussi/échoué/non testé), les étapes suivies et les journaux utiles expurgés de toute donnée personnelle.
