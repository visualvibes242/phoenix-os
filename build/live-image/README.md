# Phoenix OS Live — profil initial

Ce répertoire est le contexte de travail Debian Live Build pour le premier prototype.

La configuration est volontairement minimale : Debian 13 Trixie amd64, session XFCE, gestion réseau, audio et pile graphique Intel/Mesa générique.

## Configuration

À la racine de ce répertoire, exécuter :

```bash
lb config --distribution trixie --architectures amd64 --binary-images iso-hybrid --archive-areas "main contrib non-free-firmware" --debian-installer false
```

Les listes de paquets sont sous `config/package-lists/`.

## Pourquoi pas d'installateur ?

Le premier objectif est de valider le démarrage et le matériel en mode Live. L'installateur est volontairement désactivé pour éviter toute confusion avec une installation réelle ou une modification des partitions.

## Après le premier démarrage réussi

- relever les périphériques détectés ;
- vérifier le pilote graphique et l'accélération ;
- vérifier le Wi-Fi, le Bluetooth et l'audio ;
- mesurer la consommation mémoire au repos ;
- vérifier le comportement sur écran endommagé ;
- consigner les anomalies avant d'ajouter les personnalisations Phoenix.
