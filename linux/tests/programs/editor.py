# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""A text of sixty lines to move in, for the numpad.

It answers a line on its standard input with a line on its standard output: "place LINE COLUMN" puts the cursor there and
forgets the keys, "state" tells which keys the window got since, and where the cursor is, in JSON.
"""

import json
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

TEXT = "\n".join(f"Line {number}, apples and pears" for number in range(1, 61))
MODIFIERS = ((Gdk.ModifierType.SHIFT_MASK, "shift"), (Gdk.ModifierType.CONTROL_MASK, "control"), (Gdk.ModifierType.MOD1_MASK, "alt"))

keys = []
window = Gtk.Window(title="Numpad editor")
window.set_default_size(700, 400)
view = Gtk.TextView()
buffer = view.get_buffer()
buffer.set_text(TEXT)
scrolled = Gtk.ScrolledWindow()
scrolled.add(view)
window.add(scrolled)


def onKey(_view, event):
	name = Gdk.keyval_name(event.keyval)
	if not name.endswith(("_L", "_R", "_Lock")):
		keys.append("+".join([word for mask, word in MODIFIERS if event.state & mask] + [name]))
	return False


def onLine(channel, _condition):
	words = channel.readline().split()
	if not words:
		Gtk.main_quit()
		return False
	if words[0] == "place":
		at = buffer.get_iter_at_line_offset(int(words[1]) - 1, int(words[2]))
		buffer.place_cursor(at)
		view.scroll_to_iter(at, 0, True, 0, 0.5)
		keys.clear()
	at = buffer.get_iter_at_mark(buffer.get_insert())
	bounds = buffer.get_selection_bounds()
	print(json.dumps({
		"keys": keys, "line": at.get_line() + 1, "column": at.get_line_offset(),
		"selected": buffer.get_text(*bounds, True) if bounds else "",
		"text": buffer.get_text(*buffer.get_bounds(), True),
	}), flush=True)
	return True


view.connect("key-press-event", onKey)
window.connect("destroy", Gtk.main_quit)
GLib.io_add_watch(sys.stdin, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP, onLine)
window.show_all()
view.grab_focus()
print("ready", flush=True)
Gtk.main()
