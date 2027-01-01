#!/usr/bin/python3
import cairo
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk
import glass


class Preview(glass.Glass):
    options = ["pdf", "odt", "rtf"]
    reveal = [1.] * 3
    light = [1., 0., 0.]

    def draw(self, area, cr):
        tile = cairo.ImageSurface(cairo.FORMAT_ARGB32, 224, 224)
        self.paint(None, cairo.Context(tile))
        half = area.get_allocated_width()/2
        for i, bg in enumerate((1., 0.)):
            cr.save()
            cr.rectangle(i*half, 0, half, 224)
            cr.clip()
            cr.set_source_rgb(bg, bg, bg)
            cr.paint()
            cr.translate(i*half+26, 112)
            cr.scale(.72, .72)
            # File icon marks the starting point of the drag.
            cr.move_to(-18, -23)
            for point in [(6,-23), (18,-11), (18,23), (-18,23)]:
                cr.line_to(*point)
            cr.close_path()
            cr.set_source_rgb(.20,.42,.84)
            cr.fill()
            cr.set_source_rgb(.72,.86,1)
            cr.move_to(6,-23)
            cr.line_to(6,-11)
            cr.line_to(18,-11)
            cr.fill()
            cr.set_source_rgb(1,1,1)
            for y, width in [(-4,20),(3,20),(10,13)]:
                cr.rectangle(-10,y,width,2)
            cr.fill()
            cr.set_source_surface(tile, self.offset-112, -112)
            cr.paint()
            cr.restore()
        return True


def panel(close):
    preview = Preview()
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, border_width=18)
    header = Gtk.Label(xalign=0)
    header.set_markup('<span size="large" weight="bold">Liquid Glass</span>')
    box.add(header)
    area = Gtk.DrawingArea()
    area.set_size_request(356, 224)
    area.connect("draw", preview.draw)
    box.add(area)
    row = Gtk.Box()
    row.add(Gtk.Label(label="Transparansi"))
    value = Gtk.Label()
    row.pack_end(value, False, False, 0)
    box.add(row)
    slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 80, 1)
    slider.set_draw_value(False)
    slider.get_accessible().set_name("Transparansi dalam persen")
    transparency, offset = glass.load_settings()
    slider.set_value(transparency)
    box.add(slider)

    def update(scale):
        preview.transparency = round(scale.get_value())
        value.set_markup(f"<b>{preview.transparency}%</b>")
        area.queue_draw()

    slider.connect("value-changed", update)
    update(slider)
    position = Gtk.Box()
    position.add(Gtk.Label(label="Posisi X dari titik klik"))
    distance = Gtk.Label()
    position.pack_end(distance, False, False, 0)
    box.add(position)
    shift = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, glass.MAX_X, 1)
    shift.set_draw_value(False)
    shift.set_value(offset)
    shift.get_accessible().set_name("Jarak horizontal dalam piksel")
    box.add(shift)

    def move(scale):
        preview.offset = round(scale.get_value())
        distance.set_markup(f"<b>{preview.offset} px</b>")
        area.queue_draw()

    shift.connect("value-changed", move)
    move(shift)
    actions = Gtk.Box(spacing=8)
    reset = Gtk.Button(label="Atur ulang")
    reset.connect("clicked", lambda *_: slider.set_value(glass.DEFAULT))
    reset.connect("clicked", lambda *_: shift.set_value(glass.DEFAULT_X))
    actions.add(reset)
    apply = Gtk.Button(label="Simpan")
    apply.get_style_context().add_class("suggested-action")

    def commit(button):
        try:
            glass.save(slider.get_value(), shift.get_value())
        except OSError as error:
            dialog = Gtk.MessageDialog(transient_for=button.get_toplevel(), modal=True,
                                       message_type=Gtk.MessageType.ERROR,
                                       buttons=Gtk.ButtonsType.CLOSE,
                                       text="Pengaturan gagal disimpan")
            dialog.format_secondary_text(str(error))
            dialog.run()
            dialog.destroy()
            return
        close()

    apply.connect("clicked", commit)
    actions.pack_end(apply, False, False, 0)
    box.add(actions)
    return box


if __name__ == "__main__":
    window = Gtk.Window(title="Pengaturan Iris")
    window.set_resizable(False)
    window.add(panel(window.destroy))
    window.connect("destroy", Gtk.main_quit)
    window.show_all()
    Gtk.main()
