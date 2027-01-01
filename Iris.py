"""Jembatan seret dan lepas Nemo untuk Iris."""
import ctypes
import math
import subprocess
import time
from pathlib import Path

import importlib.util
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Nemo", "3.0")
from gi.repository import Gdk, Gio, GLib, GObject, Gtk, Nemo

ROOT = Path.home() / ".local/lib/iris"
spec = importlib.util.spec_from_file_location("iris_glass", ROOT / "glass.py")
glass = importlib.util.module_from_spec(spec)
spec.loader.exec_module(glass)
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


class Fan(Gtk.Window, glass.Glass):
    def __init__(self, x, y):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_accept_focus(False)
        self.set_app_paintable(True)
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual:
            self.set_visual(visual)
        rect = self.get_display().get_monitor_at_point(x, y).get_geometry()
        self.transparency, offset = glass.load_settings()
        window_x, self.origin_x, self.side = glass.placement(x, rect.x, rect.width, offset)
        self.cy = max(rect.y + 112, min(y, rect.y + rect.height - 112))
        self.move(window_x, self.cy - 112)
        width = min(rect.x + rect.width - window_x, max(224, x + 80 - window_x))
        self.set_default_size(width, 224)
        self.options = []
        self.effects = self.get_settings().get_property("gtk-enable-animations")
        self.ticking = False
        self.start = time.monotonic()
        self.light = [0.] * 4
        self.reveal = [0.] * 4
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
        self.pointer = self.local_point(x, y)
        if not self.requested:
            self.requested = True
            self.drag_get_data(context, Gdk.Atom.intern("text/uri-list", False), stamp)
        self.animate()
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
        self.start = time.monotonic()
        self.animate()
        self.queue_draw()

    def leave(self, *args):
        self.pointer = (0, 0)
        self.active = -1
        self.animate()

    def drop(self, widget, context, x, y, stamp):
        index = self.hit(*self.local_point(x, y))
        Gtk.drag_finish(context, index >= 0, False, stamp)
        if index >= 0:
            run(self.path, self.options[index])
        return True

    def hit(self, x, y):
        for i in range(len(self.options)):
            scale = self.zoom(i)
            if scale and pick(x/scale, y/scale, len(self.options)) == i:
                return i
        return -1

    def animate(self):
        if not self.ticking:
            self.ticking = True
            self.last = time.monotonic()
            self.add_tick_callback(self.tick)

    def tick(self, widget, clock):
        now = time.monotonic()
        dt = now - self.last
        self.last = now
        self.ticking = self.advance(now-self.start, dt)
        self.queue_draw()
        return self.ticking

    def advance(self, age, dt):
        moving = False
        for i in range(len(self.options)):
            t = min(1., max(0., (age-.022*i)/.205)) if self.effects else 1.
            self.reveal[i] = 1 + 2.35*(t-1)**3 + 1.35*(t-1)**2
            moving |= t < 1
        self.active = self.hit(*self.pointer)
        for i in range(len(self.options)):
            target = float(i == self.active)
            delta = (self.light[i]-target)*math.exp(-dt*24)
            if not self.effects or abs(delta) < .003:
                delta = 0.
            self.light[i] = target+delta
            moving |= bool(delta)
        return moving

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
        rect = context.get_device().get_display().get_monitor_at_point(x, y).get_geometry()
        _, _, side = glass.placement(x, rect.x, rect.width, glass.load_settings()[1])
        if dx > abs(dy) or (side < 0 and -dx > abs(dy)):
            self.fan = Fan(x, y)
        return False

    def end(self, widget, context):
        if self.context == context:
            self.context = None
            if self.fan:
                self.fan.destroy()
                self.fan = None
        return True
