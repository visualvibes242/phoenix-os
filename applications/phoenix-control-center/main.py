#!/usr/bin/env python3
"""Phoenix Control Center: initial GTK4 interface prototype.

Backend integrations are intentionally not implemented yet. Controls that could
change system state remain disabled until their adapters and authorization
flows are implemented and tested.
"""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk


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

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self)
        window.set_title("Phoenix Control Center")
        window.set_default_size(760, 560)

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

        notifications = self._notifications_page()
        quick_controls = self._quick_controls_page()
        tabs.add_titled(notifications, "notifications", "Notifications")
        tabs.add_titled(quick_controls, "quick-controls", "Quick Controls")

        switcher = Gtk.StackSwitcher()
        switcher.set_stack(tabs)
        switcher.set_halign(Gtk.Align.CENTER)
        switcher.set_margin_top(12)
        switcher.set_margin_bottom(12)

        root.append(switcher)
        root.append(tabs)
        window.set_child(root)
        window.present()

    def _page(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        page.set_margin_top(18)
        page.set_margin_bottom(22)
        page.set_margin_start(22)
        page.set_margin_end(22)
        return page

    def _card(self, title, description, status="Backend not connected"):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class("card")
        heading = Gtk.Label(label=title, xalign=0)
        heading.add_css_class("card-title")
        body = Gtk.Label(label=description, xalign=0, wrap=True)
        body.add_css_class("subtitle")
        state = Gtk.Label(label=status, xalign=0)
        state.add_css_class("status")
        card.append(heading)
        card.append(body)
        card.append(state)
        return card

    def _notifications_page(self):
        page = self._page()
        page.append(self._card(
            "Notification history",
            "The Phoenix notification timeline will appear here. "
            "The XFCE notification daemon is configured separately in this prototype.",
            "History integration pending",
        ))
        page.append(self._card(
            "Do not disturb",
            "Per-application permissions, quiet hours and lock-screen privacy "
            "will be managed here.",
            "Notification policy integration pending",
        ))
        button = Gtk.Button(label="Open notification settings")
        button.set_halign(Gtk.Align.START)
        button.add_css_class("suggested-action")
        button.connect("clicked", self._launch, ["xfce4-notifyd-config"])
        page.append(button)
        return page

    def _quick_controls_page(self):
        page = self._page()
        page.append(Gtk.Label(
            label="Quick system controls",
            xalign=0,
            css_classes=["title-label"],
        ))
        page.append(self._card(
            "Network", "Wi-Fi, Ethernet, saved networks, DNS and VPN.",
            "NetworkManager adapter pending",
        ))
        page.append(self._card(
            "Bluetooth", "Bluetooth radio and paired devices.",
            "BlueZ adapter pending",
        ))
        page.append(self._card(
            "Sound", "Output device, volume, microphone and per-app audio.",
            "PipeWire adapter pending",
        ))
        page.append(self._card(
            "Display & performance", "Brightness, Game Mode and power profile.",
            "Hardware and power adapters pending",
        ))
        note = Gtk.Label(
            label="Controls are intentionally inactive until their system "
                  "integrations and permission checks are implemented.",
            wrap=True,
            xalign=0,
        )
        note.add_css_class("status")
        page.append(note)
        return page

    @staticmethod
    def _launch(_button, argv):
        try:
            Gio.Subprocess.new(argv, Gio.SubprocessFlags.NONE)
        except GLib.Error:
            pass


if __name__ == "__main__":
    from gi.repository import GLib
    PhoenixControlCenter().run()
