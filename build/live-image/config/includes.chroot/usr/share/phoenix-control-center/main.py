#!/usr/bin/env python3
"""Phoenix Control Center: GTK4 interface for notifications and system controls."""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

import backend


PHOENIX_CSS = """
window { background: #15191F; color: #E8EDF3; }
headerbar { background: #202630; border: 0; }
.title-label { color: #E8EDF3; font-weight: 700; }
.subtitle { color: #AAB5C2; }
.card { background: #202630; border: 1px solid #303B49; border-radius: 12px; padding: 14px; }
.card-title { color: #E8EDF3; font-weight: 600; }
.status { color: #D8B66A; font-size: 0.85em; }
button { min-height: 36px; }
button.suggested-action { background: #F08A36; color: #15191F; }
"""


class PhoenixControlCenter(Gtk.Application):
    def __init__(self):
        super().__init__(
            application_id="org.phoenixos.ControlCenter",
            flags=Gio.ApplicationFlags.DEFAULT_FLAGS,
        )
        self.status_labels = {}
        self.action_buttons = {}
        self.window = None
        self.network_data = {}
        self.bluetooth_adapters = []

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        self.window = window
        window.set_title("Phoenix Control Center")
        window.set_default_size(760, 620)

        css = Gtk.CssProvider()
        css.load_from_data(PHOENIX_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            window.get_display(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        header = Gtk.HeaderBar()
        heading = Gtk.Label(label="Phoenix Control Center")
        heading.add_css_class("title-label")
        header.set_title_widget(heading)
        window.set_titlebar(header)

        tabs = Gtk.Stack()
        tabs.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        tabs.set_transition_duration(150)
        tabs.add_titled(self._notifications_page(), "notifications", "Notifications")
        tabs.add_titled(self._quick_controls_page(), "quick-controls", "Quick Controls")

        switcher = Gtk.StackSwitcher()
        switcher.set_stack(tabs)
        switcher.set_halign(Gtk.Align.CENTER)
        switcher.set_margin_top(12)
        switcher.set_margin_bottom(12)
        root.append(switcher)
        root.append(tabs)
        window.set_child(root)
        window.present()
        self.refresh_status()

    def _page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_margin_top(18)
        page.set_margin_bottom(22)
        page.set_margin_start(22)
        page.set_margin_end(22)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_child(page)
        scroll.set_vexpand(True)
        return scroll, page

    def _card(self, key, title, description, initial_status):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class("card")
        heading = Gtk.Label(label=title, xalign=0)
        heading.add_css_class("card-title")
        body = Gtk.Label(label=description, xalign=0, wrap=True)
        body.add_css_class("subtitle")
        state = Gtk.Label(label=initial_status, xalign=0, wrap=True)
        state.add_css_class("status")
        self.status_labels[key] = state
        card.append(heading)
        card.append(body)
        card.append(state)
        return card

    def _notifications_page(self):
        scroll, page = self._page()
        page.append(self._card(
            "notification-history", "Notification history",
            "The Phoenix notification timeline will appear here. "
            "The XFCE notification daemon is configured separately in this prototype.",
            "History integration pending",
        ))
        page.append(self._card(
            "do-not-disturb", "Do not disturb",
            "Per-application permissions, quiet hours and lock-screen privacy "
            "will be managed here.",
            "Notification policy integration pending",
        ))
        button = Gtk.Button(label="Open notification settings")
        button.set_halign(Gtk.Align.START)
        button.add_css_class("suggested-action")
        button.connect("clicked", self._launch, ["xfce4-notifyd-config"])
        page.append(button)
        return scroll

    def _quick_controls_page(self):
        scroll, page = self._page()
        heading = Gtk.Label(label="Quick system controls", xalign=0)
        heading.add_css_class("title-label")
        page.append(heading)

        refresh = Gtk.Button(label="Refresh status")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda _button: self.refresh_status())
        page.append(refresh)

        page.append(self._card(
            "network", "Network",
            "NetworkManager connection state and Wi-Fi radio status.",
            "Reading NetworkManager…",
        ))
        wifi_button = Gtk.Button(label="Wi-Fi")
        wifi_button.set_halign(Gtk.Align.START)
        wifi_button.connect("clicked", self._request_wifi_toggle)
        self.action_buttons["wifi"] = wifi_button
        page.append(wifi_button)

        page.append(self._card(
            "bluetooth", "Bluetooth",
            "BlueZ adapter availability and power state.",
            "Reading BlueZ…",
        ))
        bluetooth_button = Gtk.Button(label="Bluetooth")
        bluetooth_button.set_halign(Gtk.Align.START)
        bluetooth_button.connect("clicked", self._request_bluetooth_toggle)
        self.action_buttons["bluetooth"] = bluetooth_button
        page.append(bluetooth_button)

        page.append(self._card(
            "audio", "Sound",
            "PipeWire PulseAudio compatibility server and default output.",
            "Reading audio server…",
        ))
        page.append(self._card(
            "display", "Display & performance",
            "Brightness, Game Mode and power profile.",
            "Hardware and power adapters not implemented",
        ))
        note = Gtk.Label(
            label="Wi-Fi and Bluetooth changes require your confirmation. "
                  "The system may ask for authorization; Phoenix never uses sudo "
                  "or a privileged shell for these actions.",
            wrap=True,
            xalign=0,
        )
        note.add_css_class("status")
        page.append(note)
        return scroll

    @staticmethod
    def _format_result(result, formatter):
        if not result.get("ok"):
            return f"Unavailable: {result.get('error', 'unknown error')}"
        return formatter(result)

    def refresh_status(self):
        network = backend.read_network_status()
        self.network_data = network
        self.status_labels["network"].set_text(self._format_result(
            network,
            lambda data: (
                f"{data['state']} · Wi-Fi "
                f"{'On' if data['wifi_enabled'] else 'Off'} · "
                f"hardware {'available' if data['wifi_hardware'] else 'blocked'}"
            ),
        ))
        self.action_buttons["wifi"].set_label(
            "Turn Wi-Fi off" if network.get("ok") and network.get("wifi_enabled")
            else "Turn Wi-Fi on"
        )
        self.action_buttons["wifi"].set_sensitive(
            bool(network.get("ok") and (network.get("wifi_hardware") or network.get("wifi_enabled")))
        )

        bluetooth = backend.read_bluetooth_status()
        self.bluetooth_adapters = bluetooth.get("adapters", [])
        self.status_labels["bluetooth"].set_text(self._format_result(
            bluetooth, lambda data: data["summary"]
        ))
        self.action_buttons["bluetooth"].set_sensitive(
            bool(bluetooth.get("ok") and self.bluetooth_adapters)
        )
        if self.bluetooth_adapters:
            first = self.bluetooth_adapters[0]
            self.action_buttons["bluetooth"].set_label(
                "Turn Bluetooth off" if first["powered"] else "Turn Bluetooth on"
            )
        else:
            self.action_buttons["bluetooth"].set_label("Bluetooth unavailable")

        audio = backend.read_audio_status()
        self.status_labels["audio"].set_text(self._format_result(
            audio, lambda data: f"{data['server']} · Output: {data['sink']}"
        ))

    def _confirm(self, title, message, callback):
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.YES_NO,
            text=title,
        )
        dialog.set_secondary_text(message)
        dialog.connect("response", self._on_confirmation_response, callback)
        dialog.present()

    def _on_confirmation_response(self, dialog, response, callback):
        dialog.destroy()
        if response == Gtk.ResponseType.YES:
            callback()

    def _request_wifi_toggle(self, _button):
        if not self.network_data.get("ok"):
            return
        target = not self.network_data.get("wifi_enabled", False)
        action = "disable" if not target else "enable"
        self._confirm(
            f"{'Turn off' if not target else 'Turn on'} Wi-Fi?",
            f"Phoenix will ask NetworkManager to {action} the Wi-Fi radio. "
            "Your current wireless connection may be interrupted.",
            lambda: self._apply_wifi_toggle(target),
        )

    def _apply_wifi_toggle(self, enabled):
        result = backend.set_wifi_enabled(enabled)
        if not result.get("ok"):
            self._show_error("Wi-Fi could not be changed", result.get("error", "Unknown error"))
        self.refresh_status()

    def _request_bluetooth_toggle(self, _button):
        if not self.bluetooth_adapters:
            return
        adapter = self.bluetooth_adapters[0]
        target = not adapter["powered"]
        self._confirm(
            f"{'Turn on' if target else 'Turn off'} Bluetooth?",
            f"Change Bluetooth power for adapter {adapter.get('alias') or adapter.get('address') or adapter['path']}?",
            lambda: self._apply_bluetooth_toggle(adapter["path"], target),
        )

    def _apply_bluetooth_toggle(self, adapter_path, enabled):
        result = backend.set_bluetooth_enabled(adapter_path, enabled)
        if not result.get("ok"):
            self._show_error("Bluetooth could not be changed", result.get("error", "Unknown error"))
        self.refresh_status()

    def _show_error(self, title, message):
        dialog = Gtk.MessageDialog(
            transient_for=self.window,
            modal=True,
            message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE,
            text=title,
        )
        dialog.set_secondary_text(message)
        dialog.connect("response", lambda current, _response: current.destroy())
        dialog.present()

    @staticmethod
    def _launch(_button, argv):
        try:
            Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error as error:
            print(f"Unable to launch settings: {error}")


if __name__ == "__main__":
    PhoenixControlCenter().run()
