import math
import os
import tempfile
from pathlib import Path

import cairo
from gi.repository import GLib

DEFAULT = 11
DEFAULT_X = 48
MAX_X = 96
CONFIG = Path(GLib.get_user_config_dir()) / "iris-convert" / "transparency"


def load_settings():
    try:
        parts = CONFIG.read_text().split()
        transparency = min(80, max(0, int(parts[0])))
        # Older versions stored only transparency.
        offset = int(parts[1]) if len(parts) > 1 else DEFAULT_X
        return transparency, min(MAX_X, max(0, offset))
    except (ValueError, IndexError, OSError):
        return DEFAULT, DEFAULT_X


def save(value, offset):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=CONFIG.parent, mode="w", delete=False) as f:
        f.write(f"{min(80, max(0, round(value)))} {min(MAX_X, max(0, round(offset)))}")
    os.replace(f.name, CONFIG)


def placement(x, left, width, offset):
    # Keep the transparent drag corridor over the initial press.
    side = -1 if x + offset + 112 > left + width else 1
    center = x + side * offset
    window = min(max(left, center - 112), left + width - 224)
    return window, center - window, side


class Glass:
    origin_x = 112
    side = 1

    def local_point(self, x, y):
        return (x - self.origin_x) * self.side, y - 112

    def zoom(self, i):
        return self.reveal[i] * (.90 + .12*self.light[i])

    def paint(self, widget, cr):
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.translate(self.origin_x, 112)
        cr.scale(self.side, 1)
        labels = self.options or [self.message]
        step = math.pi / len(labels)
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        outer, inner = math.asin(8/99), math.asin(8/26)
        for i, label in enumerate(labels):
            scale = self.zoom(i) if self.options else .90
            if scale < .01:
                continue
            cr.save()
            cr.scale(scale, scale)
            a = i * step - math.pi / 2
            b = a + step
            angle = (a+b)/2
            h = self.light[i]
            cr.new_path()
            cr.arc(0, 0, 99, a+outer, b-outer)
            cr.arc_negative(0, 0, 26, b-inner, a+inner)
            cr.close_path()
            cr.push_group()
            # Soft edge, cool rim light and translucent tinted interior.
            for width, alpha in [(18,.045),(15,.09),(12,.32)]:
                cr.set_source_rgba(.04,.09+.48*h,.16+.36*h,alpha)
                cr.set_line_width(width)
                cr.stroke_preserve()
            cy = 65*math.sin(angle)
            rim = cairo.LinearGradient(20,cy-45,72,cy+43)
            rim.add_color_stop_rgba(0,1,1,1,.96)
            rim.add_color_stop_rgba(.55,.59,.85,1,.42)
            rim.add_color_stop_rgba(1,.89,1,1,.85)
            cr.set_source(rim)
            cr.set_line_width(10)
            cr.stroke_preserve()
            glass = cairo.LinearGradient(28,cy-45,60,cy+45)
            for pos, dark, mint in [
                    (0,(.43,.54,.68),(.93,1,.99)),
                    (.32,(.15,.21,.31),(.46,1,.88)),
                    (.65,(.055,.09,.16),(.17,.87,.77)),
                    (1,(.24,.33,.47),(.63,.97,1))]:
                rgb = [u+(v-u)*h for u,v in zip(dark,mint)]
                glass.add_color_stop_rgba(pos,*rgb,1)
            cr.push_group()
            cr.set_source(glass)
            cr.set_line_width(7)
            cr.stroke_preserve()
            cr.fill()
            cr.set_operator(cairo.OPERATOR_ATOP)
            shine = cairo.LinearGradient(0,cy-50,0,cy)
            shine.add_color_stop_rgba(0,1,1,1,.35)
            shine.add_color_stop_rgba(1,1,1,1,.02)
            cr.set_source(shine)
            cr.arc(32,cy-112,102,0,math.tau)
            cr.fill()
            cr.set_operator(cairo.OPERATOR_OVER)
            cr.pop_group_to_source()
            cr.paint()
            cr.pop_group_to_source()
            cr.paint_with_alpha(1-self.transparency/100)
            cr.set_source_rgb(*((.02,.14,.18) if h>.45 else (1,1,1)))
            # Reverse the reflection for text on the left-hand menu.
            cr.scale(self.side, 1)
            lines = [label.upper()] if self.options else label.replace(
                "Pilih satu file lokal", "Pilih satu|file lokal").replace(
                "Format tidak didukung", "Format|tak didukung").split("|")
            cr.set_font_size(13 if self.options and len(label)<=3 else 10.5)
            for row, title in enumerate(lines):
                left, top, width, height = cr.text_extents(title)[:4]
                x = self.side*67*math.cos(angle)-width/2-left
                y = 67*math.sin(angle)-height/2-top+13*(row-(len(lines)-1)/2)
                cr.move_to(x,y)
                if self.transparency > 30:
                    cr.text_path(title)
                    cr.set_line_width(2)
                    contrast = 1 if h > .45 else 0
                    cr.set_source_rgba(contrast, contrast, contrast, .72)
                    cr.stroke_preserve()
                    cr.set_source_rgb(*((.02,.14,.18) if h>.45 else (1,1,1)))
                    cr.fill()
                else:
                    cr.show_text(title)
            cr.restore()
        return True
