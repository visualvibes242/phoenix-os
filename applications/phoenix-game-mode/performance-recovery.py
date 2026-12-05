#!/usr/bin/env python3
"""Small login-time recovery prompt for interrupted Phoenix CPU governor sessions."""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk

import core


class PerformanceRecovery(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="org.phoenixos.PerformanceRecovery",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.session = core.CpuGovernorSession(core.performance_state_path_from_env())
        self.window = None

    def do_activate(self):
        if not self.session.has_pending_session():
            self.quit()
            return

        inspection = self.session.inspect_pending_session()
        if inspection["status"] == "invalid":
            self._show_dialog(
                "Sauvegarde de récupération non reconnue",
                "Phoenix a trouvé un fichier de récupération illisible ou non reconnu. "
                "Aucun réglage CPU n’a été modifié et le fichier est conservé pour diagnostic.",
                Gtk.MessageType.ERROR,
                Gtk.ButtonsType.CLOSE,
            )
            return

        details = (
            str(inspection["restorable"]) + " valeur(s) encore égale(s) au réglage temporaire ; "
            + str(inspection["already_original"]) + " déjà restaurée(s) ; "
            + str(len(inspection["conflicts"])) + " changement(s) externe(s) ou interface(s) indisponible(s)."
        )
        if inspection["conflicts"]:
            details += "\nLes valeurs divergentes seront préservées."
        if inspection["restorable"] == 0:
            if inspection["status"] == "already-restored":
                self._show_dialog(
                    "Réglages déjà restaurés",
                    "Les gouverneurs CPU sont déjà revenus à leurs valeurs initiales. "
                    "Phoenix peut supprimer uniquement le fichier temporaire de récupération. "
                    "Aucun réglage CPU ne sera modifié.",
                    Gtk.MessageType.INFO,
                    Gtk.ButtonsType.CANCEL,
                    confirm=True,
                    confirm_label="Nettoyer le fichier",
                )
            else:
                details += "\nAucune valeur sûre à restaurer. Le fichier reste disponible pour examen."
                self._show_dialog(
                    "Vérification d’une session interrompue",
                    details,
                    Gtk.MessageType.WARNING,
                    Gtk.ButtonsType.CLOSE,
                )
            return

        details += (
            "\n\nAprès confirmation, Phoenix restaurera uniquement les valeurs encore égales "
            "à celles qu’il avait appliquées. Aucun autre réglage ne sera écrasé."
        )
        self._show_dialog(
            "Session de performances interrompue",
            details,
            Gtk.MessageType.WARNING,
            Gtk.ButtonsType.CANCEL,
            confirm=True,
        )

    def _show_dialog(self, title, message, message_type, buttons, confirm=False, confirm_label="Restaurer les valeurs sûres"):
        self.window = Gtk.ApplicationWindow(application=self)
        self.window.set_title("Phoenix — récupération des performances")
        self.window.set_default_size(420, 160)
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            modal=True,
            message_type=message_type,
            buttons=buttons,
            text=title,
        )
        dialog.set_secondary_text(message)
        if confirm:
            dialog.add_button(confirm_label, Gtk.ResponseType.ACCEPT)
        dialog.connect("response", self._on_dialog_response)
        dialog.present()

    def _on_dialog_response(self, dialog, response):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            self.quit()
            return
        try:
            result = self.session.restore()
            if result["status"] == "needs-review":
                message = (
                    "Restauration partielle. Les changements externes ont été préservés. "
                    "Vérification nécessaire pour : " + ", ".join(result["conflicts"])
                    + ". La sauvegarde est conservée."
                )
                kind = Gtk.MessageType.WARNING
            elif result["status"] == "restored":
                message = (
                    str(result["restored"])
                    + " réglage(s) CPU restauré(s). La sauvegarde temporaire a été supprimée."
                )
                kind = Gtk.MessageType.INFO
            else:
                message = "Aucun réglage temporaire à restaurer."
                kind = Gtk.MessageType.INFO
        except (OSError, ValueError, RuntimeError) as error:
            message = "Restauration impossible ; sauvegarde conservée : " + str(error)
            kind = Gtk.MessageType.ERROR
        self._show_dialog(
            "Résultat de la récupération",
            message,
            kind,
            Gtk.ButtonsType.CLOSE,
        )


if __name__ == "__main__":
    PerformanceRecovery().run([])
