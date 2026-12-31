#!/usr/bin/env python3
# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""Lays out Numpad Nav Mode as an add-on for Linda, the screen reader of Sona Linux, which is NVDA's own source brought to Linux.

  python3 linux/make_addon.py numpadNavMode-VERSION.nvda-addon OUT

The first is the add-on as its own build (scons) makes it for Windows. OUT becomes the add-on's folder. The program is not
changed but for one thing: it asks _numpadNavModeNumLock.py, which comes with it, whether Num Lock is on. That file says why. The
manifest gets the line "platforms = windows, linux", which Linda needs to load an add-on, and every guide begins with what its
words mean in Linda.
"""

import re
import sys
import zipfile
from pathlib import Path

PLATFORMS = "platforms = windows, linux"
NUM_LOCK = Path(__file__).with_name("_numpadNavModeNumLock.py")
ASKS = "winUser.getKeyState(winUser.VK_NUMLOCK)"
ASKS_HERE = f"{NUM_LOCK.stem}.getState()"
IMPORT = "import winUser  # NLM\n"
IN_LINDA = """
<div lang="en">
<h2>In Linda, on Sona Linux</h2>
<p>This is Numpad Nav Mode for Linda, the screen reader of Sona Linux. Linda is NVDA's own source, brought to Linux, and this is
the same add-on that runs in NVDA on Windows. Where this guide and the add-on's messages say NVDA, that is Linda. The NVDA key is
the Linda key: Insert, or Caps Lock where you chose it. Where they say Windows navigation, the numpad works as it does without a
screen reader: Home, End, Page Up, Page Down and the four arrows.</p>
<p>Press Alt+Linda+Numpad Plus to switch, with Num Lock off. "Numpad mode Windows" means 7 is Home, 1 is End, 9 is Page Up, 3 is
Page Down, and 8, 2, 4 and 6 are the arrows. "Numpad mode NVDA" means the numpad reads and moves for Linda again.</p>
<p>The add-on comes as a package. <code>numpad-nav-mode-linda-setup</code>, or the entry "Add Numpad Nav Mode to Linda" in the
applications menu, puts it into Linda, updates it and takes it out again.</p>
</div>
"""


def manifest(text):
	version = re.search(r"^version = .*$", text, re.MULTILINE)
	if version is None or re.search(r"^platforms\s*=", text, re.MULTILINE):
		sys.exit("The manifest has no line that begins with: version =, or it names platforms already.")
	return text.replace(version[0], version[0] + "\n" + PLATFORMS, 1)


def guide(text, name):
	"""The words about Linda go under the title of the guide."""
	before, end, after = text.partition("</h1>")
	if not end:
		sys.exit(f"The guide {name} has no title.")
	return before + end + IN_LINDA + after


def program(text):
	"""The program asks for Num Lock in three places: at the start, at the end, and before it changes it."""
	if (text.count(ASKS), text.count(IMPORT)) != (3, 1):
		sys.exit(f"The program does not have {ASKS} three times and its import once. Look at how it asks for Num Lock now.")
	return text.replace(ASKS, ASKS_HERE).replace(IMPORT, f"{IMPORT}from globalPlugins import {NUM_LOCK.stem}\n")


def change(path, how, *more):
	path.write_text(how(path.read_text(encoding="utf-8"), *more), encoding="utf-8", newline="\n")


def make(bundle, out):
	with zipfile.ZipFile(bundle) as archive:
		archive.extractall(out)
	change(out / "manifest.ini", manifest)
	change(out / "globalPlugins" / "numpadNavMode.py", program)
	(out / "globalPlugins" / NUM_LOCK.name).write_bytes(NUM_LOCK.read_bytes())
	guides = sorted((out / "doc").glob("*/readme.html"))
	if out / "doc" / "en" / "readme.html" not in guides:
		sys.exit("The add-on has no English guide.")
	for path in guides:
		change(path, guide, path.parent.name)
	languages = sorted(path.parent.parent.name for path in (out / "locale").glob("*/LC_MESSAGES/nvda.mo"))
	print(f"{len(languages)} translations, {len(guides)} guides")


if __name__ == "__main__":
	if len(sys.argv) != 3:
		sys.exit("usage: make_addon.py ADDON OUT")
	make(Path(sys.argv[1]), Path(sys.argv[2]))
