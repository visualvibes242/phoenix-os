# Décision 0005 — stratégie d'occultation du Screen Cropper sous X11

- **Statut :** proposition retenue pour un prototype expérimental, validation requise
- **Date :** 2026-12-05
- **Périmètre :** session XFCE/X11 du prototype Phoenix OS
- **Ne constitue pas :** une autorisation d'activer un recadrage automatique ou une preuve de compatibilité matérielle

## Contexte

Le Screen Cropper sait analyser un rectangle dans les dimensions logiques d'une sortie RandR et en dessiner un aperçu schématique. Il ne modifie pas l'écran.

L'objectif est de réserver une bande inutilisable sur un bord de l'écran endommagé, notamment le côté droit, afin que les fenêtres normales maximisées restent dans la zone visible.

Il faut distinguer :
- **zone physique occultée :** les pixels concernés reçoivent une surface noire au-dessus du bureau ;
- **zone de travail réduite :** le gestionnaire de fenêtres évite cette bande pour les fenêtres maximisées ;
- **résolution du signal :** le mode physique de la dalle reste inchangé dans cette proposition.

## Options examinées

### A. Modifier directement la sortie avec RandR

--fb modifie les dimensions du framebuffer X ; --panning définit une zone de déplacement et peut déplacer le CRTC avec le pointeur ; --transform applique une matrice géométrique à la sortie. Ces options ne sont pas interchangeables et ne garantissent pas à elles seules une bande noire fixe sur un bord physique.

Les résultats dépendent du serveur X, du pilote, des propriétés de la sortie, du mode actif et de la dalle. Une résolution plus faible peut aussi être mise à l'échelle sur toute la dalle. Cette approche risque de produire un zoom, un déplacement du bureau, une déformation ou une disposition multi-écran inattendue.

**Décision :** ne pas utiliser ces mécanismes pour la première version d'occultation. Les garder comme pistes de laboratoire, sans bouton Apply.

### B. Fenêtre d'occultation de type dock avec réservation EWMH

Créer une petite application X11 non privilégiée qui affiche une surface noire sur la bande exclue et annonce son rôle de dock avec _NET_WM_WINDOW_TYPE_DOCK et _NET_WM_STRUT_PARTIAL.

La spécification EWMH définit les struts comme des zones réservées au bord du bureau. Le gestionnaire de fenêtres peut alors les retirer de la zone de travail, afin que les fenêtres maximisées n'occupent pas cette bande. La fenêtre d'occultation et la réservation doivent être dimensionnées et positionnées à partir de la géométrie réelle de la sortie.

Avantages attendus :
- aucun changement de mode, de framebuffer, de panning ou de transformation RandR ;
- aucun privilège administrateur ;
- fermeture de l'application = disparition de l'occultation et libération de la zone réservée ;
- géométrie contrôlée et réversible dans la session utilisateur.

Limites à tester :
- prise en charge réelle des struts partiels par Xfwm4 et comportement sur plusieurs écrans ;
- empilement, focus, clics, captures d'écran, notifications et fenêtres maximisées ;
- fenêtres plein écran et jeux pouvant recouvrir ou contourner l'occultation ;
- verrouillage de session, changement d'utilisateur, veille et reprise ;
- comportement en cas de crash du processus ou du gestionnaire de fenêtres.

**Décision :** retenir cette option comme premier prototype expérimental, uniquement pour une bande contiguë au bord global du bureau X11, avec un seul écran actif. Les struts EWMH décrivent les bords de la fenêtre racine, pas une zone de travail indépendante pour chaque moniteur ; les configurations multi-écrans étendues sont donc refusées dans la première version. Ne pas prétendre que cette méthode coupe électriquement la dalle : elle masque visuellement la zone dans le bureau X11.

### C. Propriétés de mise à l'échelle ou d'underscan du connecteur

Certaines sorties/pilotes peuvent exposer des propriétés DRM ou RandR de mise à l'échelle, de centrage ou d'underscan. Leur présence et leur sémantique ne sont pas garanties. Un underscan symétrique ne répond pas nécessairement au besoin d'exclure uniquement le bord droit.

**Décision :** inventorier ces propriétés en lecture seule pour information, mais ne pas les modifier automatiquement dans le premier prototype.

## Architecture proposée pour le prototype B

1. Lire à nouveau l'inventaire des sorties et leurs géométries juste avant activation.
2. Vérifier que la session est X11, qu'un gestionnaire de fenêtres compatible EWMH est présent, qu'une seule sortie est active et que sa géométrie correspond à tout le bureau racine.
3. Limiter la première version à une bande rectangulaire collée à un seul bord (gauche, droite, haut ou bas). Refuser les rectangles intérieurs et les configurations ambiguës.
4. Afficher une fenêtre noire non privilégiée de type dock, avec les propriétés EWMH nécessaires à la réservation de la zone.
5. Vérifier après affichage la présence du dock et l'évolution de _NET_WORKAREA. Si le gestionnaire ne réserve pas la zone attendue, fermer le dock et signaler l'indisponibilité.
6. Garder un bouton Désactiver le recadrage toujours accessible dans Phoenix Control Center. La fermeture du processus doit aussi retirer le masque et sa réservation.
7. Ne jamais enregistrer une configuration permanente au démarrage avant validation des scénarios de crash, de session et de multi-écran.

## Règles de sécurité

- Pas de sudo, de service root, de règle Polkit ou d'écriture dans sysfs.
- Pas d'appel à xrandr --fb, --panning, --scale ou --transform dans ce prototype.
- Pas de changement de résolution ou de fréquence.
- Une seule sortie active, couvrant tout le bureau racine, et un seul bord par activation. Refuser les bureaux multi-écrans étendus ou les sorties dont les coordonnées ne coïncident pas avec le bureau racine.
- Si la sortie, la géométrie ou le gestionnaire de fenêtres change, désactiver le masque plutôt que deviner une nouvelle position.
- Les dimensions doivent être bornées à la sortie sélectionnée et la zone conservée doit rester strictement positive.
- Le masque n'est pas une réparation matérielle et ne garantit pas qu'un panneau endommagé soit électriquement inactif.
- Le mode plein écran est une limite explicite : il doit être testé. Tant que son comportement n'est pas fiable, Phoenix doit avertir que le recadrage peut ne pas s'appliquer aux applications plein écran.

## Critères avant toute intégration utilisateur

- Le dock apparaît exactement sur la bande choisie et reste noir.
- _NET_WORKAREA reflète la zone utile attendue.
- Les fenêtres normales et maximisées restent dans la zone utile.
- Les fenêtres non maximisées peuvent être déplacées sans rester cachées sous le masque.
- Le retrait du dock restaure immédiatement la zone de travail initiale.
- Un crash du processus ne laisse ni strut persistant ni configuration RandR modifiée.
- Le comportement est vérifié sur une sortie unique, plusieurs orientations et différentes résolutions. Les configurations multi-écrans étendues sont refusées proprement dans cette version.
- Le plein écran, l'écran verrouillé, la veille/reprise et les captures sont documentés.
- Le prototype est essayé d'abord en VM, puis sur matériel réel ; la VM ne valide pas le comportement physique de la dalle.

## Sources techniques

- Manuel XRandR : --fb, --panning et --transform ont des effets distincts.
- Spécification EWMH, sections _NET_WM_WINDOW_TYPE, _NET_WM_STRUT_PARTIAL et _NET_WORKAREA : le dock peut réserver une zone au bord du bureau ; le gestionnaire de fenêtres doit être vérifié en pratique.

## Conséquence

Le Screen Cropper reste en mode aperçu tant que le prototype d'occultation EWMH n'a pas passé les tests. Cette décision privilégie une couche de session réversible plutôt qu'une transformation du signal d'affichage.