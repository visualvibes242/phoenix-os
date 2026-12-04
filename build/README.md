# Construction de Phoenix OS

Ce dossier contient la recette de construction de la première image Phoenix OS.

## Premier objectif : image Live de développement

Le premier jalon est une image Live x86_64 basée sur Debian 13 « Trixie », avec XFCE et les services essentiels. Elle sert à tester le démarrage, la session graphique et le matériel. **L'installateur est désactivé** : cette image ne doit pas proposer d'installation sur le disque interne.

La configuration Live Build se trouve dans `live-image/`. Le script d'automatisation est `scripts/build-live-iso.sh` à la racine du dépôt.

## Environnement de construction

Utiliser une machine Debian 13 Trixie amd64, physique ou virtuelle. Une connexion Internet et plusieurs gigaoctets d'espace libre sont nécessaires pour télécharger les paquets et générer l'image. Ne pas utiliser le portable cible comme machine de compilation tant que son stockage et son état ne sont pas vérifiés.

Installer les outils nécessaires :

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

## Construire l'ISO

Depuis la racine du dépôt :

```bash
chmod +x scripts/build-live-iso.sh
./scripts/build-live-iso.sh
```

Le script :
1. vérifie qu'il tourne sur Debian 13 Trixie amd64 ;
2. vérifie la présence des outils de construction ;
3. configure Debian Live Build ;
4. lance la construction de l'image ;
5. affiche le nom et la taille de l'ISO générée.

Il demande les droits administrateur via `sudo`. Il ne lance aucune installation sur un disque et ne modifie aucune partition. Il ne fait pas non plus de mise à niveau du système hôte.

## Tester dans VirtualBox

1. Créer une machine virtuelle Debian (64 bits).
2. Pour le premier essai, allouer environ 2 processeurs et 2 à 3 Go de RAM, sans dépasser la mémoire disponible sur l'hôte.
3. Créer un disque virtuel de 20 à 30 Go, à allocation dynamique ; il ne sera pas utilisé pour installer Phoenix pendant le test Live.
4. Attacher le fichier ISO au lecteur optique virtuel.
5. Démarrer sur l'ISO et choisir la session Live. **Ne pas lancer d'installation.**

La VM permet de vérifier le démarrage, XFCE et les fonctions logicielles de base. Elle ne valide pas complètement l'accélération Intel UHD, le Wi-Fi physique, le pavé tactile, l'écran endommagé ou les températures du portable.

## Limites et validation

- La liste de paquets est un point de départ et doit être validée par une première compilation.
- Les noms et disponibilités des firmwares peuvent évoluer selon Debian et les dépôts activés.
- L'identité visuelle ajoutée comprend un fond d'écran SVG, des réglages XFCE de base et une première barre XFCE native.
- La barre utilise Whisker Menu (recherche et favoris), la liste des fenêtres, la zone de notification et l'horloge. Son positionnement, ses plugins et les fichiers .desktop des favoris doivent être testés dans l'ISO.
- L'ouverture automatique de session est réservée à l'image Live de test ; elle ne doit pas être reprise telle quelle dans un futur système installé.
- Le menu n'est pas encore une application Phoenix sur mesure : la recherche globale de fichiers et réglages, les contrôles rapides et le centre de notifications restent à implémenter.
- Une compilation réussie ne signifie pas que le système est prêt à être installé.
- Avant toute future installation ou expérimentation sur le portable, il faudra une procédure distincte de sauvegarde, d'inspection des partitions et de validation du dual boot.
