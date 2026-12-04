# Pile technologique

**Statut :** choix envisagés, sous réserve de prototypes et de compatibilité Debian Stable.

| Domaine | Technologie envisagée | Rôle |
|---|---|---|
| Distribution | Debian Stable | Base système |
| Bureau | XFCE | Session de bureau |
| Affichage initial | X11 | Compatibilité de départ |
| Graphique Intel | i915, Mesa, Vulkan/ANV si disponible | Accélération graphique |
| Audio | PipeWire, WirePlumber | Audio |
| Réseau | NetworkManager | Connexions réseau |
| Services | systemd | Démarrage et supervision |
| Paquets | APT, Flatpak | Installation logicielle |
| Interface | GTK 4, GTK 3 si nécessaire | Applications graphiques |
| Logique applicative | Python | Prototypes et applications |
| Services système | Rust | Services nécessitant robustesse et contrôle |
| Scripts | Bash | Build et maintenance |
| Communication | D-Bus | IPC local |
| Autorisations | Polkit | Actions privilégiées |
| Image Live | Debian Live Build | Construction ISO |

## Langages

- **Python** pour les interfaces, prototypes, diagnostics et outils non critiques.
- **Rust** pour les services système et composants où sûreté mémoire et robustesse sont importantes.
- **Bash** pour les scripts d'installation, de build et de maintenance.
- **CSS** pour le style des interfaces GTK.

Le choix du langage ne doit pas imposer une réécriture inutile. Utiliser les bibliothèques et outils Debian lorsqu'ils sont adaptés.

## Outils de développement envisagés

- Git et GitHub.
- VS Code ou éditeur équivalent.
- pytest, Ruff et mypy pour les composants Python selon le besoin.
- cargo test et Clippy pour Rust.
- ShellCheck pour Bash.
- Meson/Ninja lorsque requis par les composants concernés.
- QEMU/KVM pour les essais en machine virtuelle, selon l'hôte disponible.

Les versions précises seront figées dans la documentation de build après validation sur la version Debian retenue.
