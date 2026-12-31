"""Jembatan seret dan lepas Nemo untuk Iris."""
import ctypes
import math
import subprocess
import time
from pathlib import Path

import cairo
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Nemo", "3.0")
from gi.repository import Gdk, Gio, GLib, GObject, Gtk, Nemo

ROOT = Path.home() / ".local/lib/iris"
BIN = str(ROOT / "iris")
pick = ctypes.CDLL(str(ROOT / "libiris.so")).iris_pick
pick.argtypes = [ctypes.c_double, ctypes.c_double, ctypes.c_int]
pick.restype = ctypes.c_int


def run(path, target):
    proc = Gio.Subprocess.new([BIN, path, target],
                              Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE)

    def done(p, result):
        try:
            _, out, err = p.communicate_utf8_finish(result)
            message = out.strip() if p.get_successful() else err.strip()[-300:]
        except GLib.Error as error:
            message = str(error)
        subprocess.Popen(["notify-send", "Iris", message])

    proc.communicate_utf8_async(None, None, done)


class Fan(Gtk.Window):
    def __init__(self, x, y):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_accept_focus(False)
        self.set_app_paintable(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        rect = self.get_display().get_monitor_at_point(x, y).get_geometry()
        self.cx = min(x + 6, rect.x + rect.width - 112)
        self.cy = max(rect.y + 112, min(y, rect.y + rect.height - 112))
        self.move(self.cx - 112, self.cy - 112)
        self.set_default_size(224, 224)
        self.options = []
        self.active = -1
        self.message = "Membaca…"
        self.requested = False
        self.pointer = (0, 0)
        self.drag_dest_set(Gtk.DestDefaults(0),
                           [Gtk.TargetEntry.new("text/uri-list", 0, 1)], Gdk.DragAction.COPY)
        self.drag_dest_set_track_motion(True)
        for signal, callback in [("draw", self.paint), ("drag-motion", self.motion),
                                 ("drag-data-received", self.receive), ("drag-drop", self.drop),
                                 ("drag-leave", self.leave)]:
            self.connect(signal, callback)
        self.show_all()

    def motion(self, widget, context, x, y, stamp):
        self.pointer = (x-112, y-112)
        if not self.requested:
            self.requested = True
            self.drag_get_data(context, Gdk.Atom.intern("text/uri-list", False), stamp)
        self.active = pick(x-112, y-112, len(self.options))
        Gdk.drag_status(context, Gdk.DragAction.COPY, stamp)
        self.queue_draw()
        return True

    def receive(self, widget, context, x, y, data, info, stamp):
        uris = data.get_uris() or []
        self.message = "Pilih satu file lokal"
        if len(uris) == 1:
            self.path = Gio.File.new_for_uri(uris[0]).get_path()
            if self.path:
                self.options = subprocess.check_output(
                    [BIN, "--formats", self.path], text=True).split()
                self.message = "Format tidak didukung"
        self.active = pick(*self.pointer, len(self.options))
        self.queue_draw()

    def leave(self, *args):
        self.pointer = (0, 0)
        self.active = -1
        self.queue_draw()

    def drop(self, widget, context, x, y, stamp):
        index = pick(x-112, y-112, len(self.options))
        Gtk.drag_finish(context, index >= 0, False, stamp)
        if index >= 0:
            run(self.path, self.options[index])
        return True

    def paint(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.translate(112, 112)
        labels = self.options or [self.message]
        step = math.pi / len(labels)
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        # Offset each side by 8 px, then expand by 5 for rounded corners.
        outer, inner = math.asin(8/99), math.asin(8/26)
        for i, label in enumerate(labels):
            a = i * step - math.pi / 2
            b = a + step
            angle = (a+b)/2
            active = i == self.active
            cr.new_path()
            cr.arc(0, 0, 99, a+outer, b-outer)
            cr.arc_negative(0, 0, 26, b-inner, a+inner)
            cr.close_path()
            gradient = cairo.LinearGradient(0, -104, 80, 104)
            colors = ((.52, 1, .82), (.14, .83, .71)) if active else (
                (.18, .22, .30), (.065, .085, .14))
            for stop, rgb in enumerate(colors):
                gradient.add_color_stop_rgb(stop, *rgb)
            cr.set_source(gradient)
            cr.set_line_width(10)
            cr.stroke_preserve()
            cr.fill()
            cr.set_source_rgb(*((.025, .18, .17) if active else (.94, .96, 1)))
            lines = [label.upper()] if self.options else label.replace(
                "Pilih satu file lokal", "Pilih satu|file lokal").replace(
                "Format tidak didukung", "Format|tak didukung").split("|")
            cr.set_font_size(12 if self.options and len(label) <= 3 else 10)
            for row, title in enumerate(lines):
                left, top, width, height = cr.text_extents(title)[:4]
                x = 67*math.cos(angle)-width/2-left
                y = 67*math.sin(angle)-height/2-top+13*(row-(len(lines)-1)/2)
                cr.move_to(round(x), round(y))
                cr.show_text(title)
        return True


class Iris(GObject.GObject, Nemo.MenuProvider):
    def __init__(self):
        super().__init__()
        self.press = self.fan = self.context = None
        for signal, fn in [("button-press-event", self.pressed), ("drag-begin", self.begin),
                           ("button-release-event", self.released), ("drag-end", self.end)]:
            GObject.add_emission_hook(Gtk.Widget, signal, fn)

    def get_file_items(self, *args):
        return []

    def get_background_items(self, *args):
        return []

    def pressed(self, widget, event):
        self.press = None
        if event.get_button()[1] == 1 and event.type == Gdk.EventType.BUTTON_PRESS:
            _, x, y = event.get_root_coords()
            self.press = (time.monotonic(), int(x), int(y), widget.get_toplevel())
        return True

    def released(self, widget, event):
        self.press = None
        return True

    def begin(self, widget, context):
        press, self.press = self.press, None
        if not press or press[3] != widget.get_toplevel() or time.monotonic()-press[0] < .45:
            return True
        if not any(t.name() == "text/uri-list" for t in context.list_targets()):
            return True
        self.context = context
        GLib.timeout_add(12, self.direction, context, press[1], press[2])
        return True

    def direction(self, context, x, y):
        if self.context != context:
            return False
        _, px, py = context.get_device().get_position()
        dx, dy = px-x, py-y
        if math.hypot(dx, dy) < 12:
            return True
        if dx > abs(dy):
            self.fan = Fan(x, y)
        return False

    def end(self, widget, context):
        if self.context == context:
            self.context = None
            if self.fan:
                self.fan.destroy()
                self.fan = None
        return True
