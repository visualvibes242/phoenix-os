# Construction de Phoenix OS

Ce dossier contient les recettes de construction de l'image Phoenix OS.

## Premier objectif : image Live de développement

Le premier jalon est une image Live x86_64 basée sur Debian 13 « Trixie », avec XFCE et les services essentiels. Elle sert uniquement à tester le démarrage, le matériel et la session graphique. Elle n'installe rien sur le disque interne.

La configuration Live Build se trouve dans `live-image/`.

## Environnement de construction

Utiliser de préférence une machine Linux Debian 13 amd64 dédiée ou une machine virtuelle. Ne pas construire l'image sur le portable cible tant que son stockage et son état ne sont pas vérifiés.

Paquets hôte nécessaires :

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

## Construire

Depuis la racine du dépôt :

```bash
cd build/live-image
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" --debian-installer false
sudo lb build
```

Le résultat attendu est une image ISO dans le répertoire de build. Le nom exact dépend de la configuration Live Build.

## Tester avant toute installation

1. Vérifier le fichier ISO et son empreinte.
2. Démarrer l'image dans QEMU/KVM.
3. Tester le menu de démarrage et la session XFCE.
4. Vérifier réseau, audio, affichage et arrêt/redémarrage.
5. Tester ensuite sur une clé USB de test, en choisissant explicitement le démarrage USB dans le menu firmware.

**Ne pas lancer d'installation sur le disque interne.** Le premier prototype est une session Live uniquement. La prise en charge de l'installateur et du dual boot sera étudiée dans un jalon distinct, avec une procédure de sauvegarde et de validation des partitions.

## Limites

- Cette configuration est un point de départ, pas une image validée.
- La liste de paquets devra être testée sur Debian 13.
- Les firmwares exacts dépendront du matériel détecté.
- Aucun thème ou service Phoenix spécifique n'est encore implémenté.
