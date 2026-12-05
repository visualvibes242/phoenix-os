# Phoenix Screen Mask — prototype isolé

Prototype expérimental de masquage logiciel d'une bande située sur un bord du bureau X11.

## État

- Implémentation initiale et tests unitaires ajoutés au dépôt ; les tests doivent encore être exécutés par CI ou localement, et le comportement graphique **n'est pas encore validé** sous Xfwm4.
- Non intégré au Phoenix Control Center.
- Ne constitue pas une fonction de recadrage prête à l'emploi.

## Dépendances

Sur Debian :

```bash
sudo apt install python3-xlib x11-xserver-utils
```

Le paquet `python3-xlib` est ajouté à la liste du bureau Phoenix Live.

## Lancement manuel

Depuis une session X11 (pas Wayland), avec une seule sortie active couvrant exactement tout le bureau racine :

```bash
python3 applications/phoenix-control-center/screen-mask.py --edge right --size 160
```

Bords acceptés : `left`, `right`, `top`, `bottom`. La taille est limitée à 40 % de la dimension correspondante. Arrêter avec Ctrl+C. Le processus ne demande pas de privilèges administrateur.

## Garde-fous

- Refuse Wayland, l'absence de DISPLAY, les sorties multiples ou une sortie qui ne couvre pas exactement le bureau racine.
- Vérifie les propriétés EWMH annoncées par le gestionnaire de fenêtres.
- Affiche un dock noir et demande une réservation EWMH du bord.
- Vérifie que `_NET_WORKAREA` évolue exactement comme attendu ; sinon, détruit immédiatement la fenêtre et échoue.
- Ne change ni résolution, ni fréquence, ni framebuffer, ni panning, ni transformation RandR.
- Le dock et ses propriétés appartiennent au processus X11 : une fermeture normale détruit la fenêtre ; la fermeture de la connexion X libère aussi ses ressources.
- Ne pas utiliser en production : le comportement plein écran, multi-bureau, verrouillage, veille/reprise et crash du gestionnaire de fenêtres doit être testé.

## Tests automatisés sans serveur graphique

Les calculs purs sont séparés dans `screen_mask_core.py`. Ils peuvent être testés sans X11 ni python-xlib :

```bash
python3 -m unittest discover -s tests -p "test_screen_mask_core.py" -v
```

La suite couvre la lecture des sorties RandR, le refus des configurations multi-écrans, la limite de 40 %, les zones de travail attendues et les 12 valeurs EWMH des struts. Une GitHub Actions exécute aussi la compilation Python et ces tests lors des changements concernés.

Ces tests ne valident pas le comportement réel d'Xfwm4, l'affichage noir, le stacking ou la restauration graphique.

## Validation requise

1. Construire l'ISO Debian Live et démarrer en VM.
2. Vérifier que le lancement est refusé si plusieurs sorties sont actives.
3. Sur une seule sortie, vérifier la bande noire et la zone de travail pour chaque bord.
4. Vérifier fenêtres maximisées, fenêtres normales, bureaux virtuels, notifications et captures d'écran.
5. Arrêter avec Ctrl+C et vérifier le retour immédiat de la zone de travail.
6. Tester SIGTERM et arrêt forcé du processus ; vérifier qu'aucun strut ne persiste.
7. Tester plein écran, verrouillage, veille/reprise et changement de résolution.
8. Refaire les essais sur le portable réel ; la VM ne valide pas le comportement physique de la dalle.

Un échec de l'un des contrôles doit laisser le Screen Cropper en mode aperçu uniquement.
