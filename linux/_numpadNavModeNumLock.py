# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""Tells Numpad Nav Mode whether Num Lock is on, in Linda on Linux.

The add-on asks for it once, as the screen reader starts, to turn Num Lock on or off and to put it back at the end. Where Linda
reads the keys from an X display, her winUser.getKeyState says that Num Lock is off until the first key is pressed. If it was on,
the add-on then did the opposite of what the person chose. So here the display itself is asked."""

import winUser
from logHandler import log


def getState() -> int:
	"""1 while Num Lock is on and 0 while it is off, as winUser.getKeyState says it on Windows."""
	state = winUser.getKeyState(winUser.VK_NUMLOCK)
	try:
		from linuxPlatform import displayServer

		if displayServer.isWayland():
			# There Linda has it from the keyboard, and it is right from the beginning.
			return state
		from Xlib import X, display

		connection = display.Display()
		try:
			return int(bool(connection.screen().root.query_pointer().mask & X.Mod2Mask))
		finally:
			connection.close()
	except Exception:
		log.debugWarning("The display does not say whether Num Lock is on; what Linda knows is taken", exc_info=True)
		return state
