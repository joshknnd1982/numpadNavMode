# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""Numpad Nav Mode in a real, running Linda: every numpad key with every modifier, typed as somebody types it into a text, and
what the text's program got. It has the tests that the add-on's author asks for in tests.md, and the settings."""

import gettext
import json
import sys
import time
import unicodedata
from pathlib import Path

import desktopSession
import pytest
from lindaRig import ADDON, Session, configFolder
from webSession import startFirefox

pytestmark = pytest.mark.rigSession("x11")

EDITOR = Path(__file__).parent / "programs" / "editor.py"
#: Linda's key, by keyboard layout, and the lines for nvda.ini that choose the layout.
LAYOUTS = {
	"desktop": ("Insert", "[keyboard]\nNVDAModifierKeys = 6\nkeyboardLayout = desktop"),
	"laptop": ("Caps_Lock", "[keyboard]\nNVDAModifierKeys = 1\nkeyboardLayout = laptop"),
}
ROUTES = (("desktop", "x11"), ("desktop", "kernel"), ("laptop", "x11"), ("laptop", "kernel"))
#: The keys of the numpad with Num Lock off, by the number on them, and what each is in Windows mode, as GTK names it.
NUMPAD = {7: "KP_Home", 8: "KP_Up", 9: "KP_Prior", 4: "KP_Left", 6: "KP_Right", 1: "KP_End", 2: "KP_Down", 3: "KP_Next"}
MEANS = {7: "Home", 8: "Up", 9: "Page_Up", 4: "Left", 6: "Right", 1: "End", 2: "Down", 3: "Page_Down"}
MODIFIERS = ("", "shift+", "control+", "shift+control+")
START = (30, 12)
LINE = "Line 30, apples and pears"
LAST = len("Line 60, apples and pears")
#: Where the cursor is after each key from line 30, column 12, which is after the third letter of "apples". The lines of Page
#: Up and Page Down depend on the size of the window: None.
LANDS = {
	"7": (30, 0), "8": (29, 12), "9": None, "4": (30, 11), "6": (30, 13), "1": (30, len(LINE)), "2": (31, 12), "3": None,
	"control+7": (1, 0), "control+1": (60, LAST), "control+4": (30, 9), "control+6": (30, 15),
}
GESTURES = """
	import inputCore
	result = sorted([gesture, cls.__name__, script] for cls, gesture, script in inputCore.manager.userGestureMap.getScriptsForAllGestures())
"""
NUM_LOCK = "import winUser\nresult = winUser.getKeyState(winUser.VK_NUMLOCK)"


@pytest.fixture
def start(desktop, tmp_path):
	"""start(...) gives a Session; every one of them is stopped at the end."""
	sessions = []

	def make(config=None, *, layout="desktop", more="", files=None, **options):
		if config is None:
			config = configFolder(tmp_path / f"config{len(sessions)}", files=files, more=LAYOUTS[layout][1] + "\n" + more)
		sessions.append(Session(desktop, tmp_path, config, **options))
		sessions[-1].key = LAYOUTS[layout][0]
		return sessions[-1]
	yield make
	for session in sessions:
		session.close()


class Editor:
	def __init__(self, session):
		self.session = session
		mark = session.mark()
		self.program = session.desktop.startApp([sys.executable, str(EDITOR)], title="Numpad editor")
		assert self.program.stdout.readline() == "ready\n"
		desktopSession.activate("Numpad editor")
		session.heard("Numpad editor", since=mark)
		session.quiet(mark)

	def ask(self, line):
		self.program.stdin.write(line + "\n")
		self.program.stdin.flush()
		return json.loads(self.program.stdout.readline())

	def after(self, chord, *, place=START, seconds=0.35):
		"""What the program got from this chord with the cursor at this place, and where the cursor is now."""
		if place:
			self.ask("place {} {}".format(*place))
			time.sleep(0.05)
		self.session.press(chord)
		time.sleep(seconds)
		return self.ask("state")


def toggle(session, mode):
	mark = session.mark()
	session.press(f"alt+{session.key}+KP_Add")
	session.heard(f"Numpad mode {mode}.", since=mark)
	assert session.quiet(mark, 0.4) == [f"Numpad mode {mode}."]


def switched(keys):
	"""The names without the difference between the numpad's Home and the other Home, which programs do not make.

	Linda sends F24, a key no keyboard has, after Control+Shift with a key that she keeps, so that a program does not take
	Control+Shift for a chord of its own. The programs do nothing with it."""
	names = {"KP_Next": "Page_Down", "KP_Prior": "Page_Up"}
	plain = []
	for key in keys:
		*modifiers, name = key.split("+")
		if name != "F24":
			plain.append("+".join([*modifiers, names.get(name, name.replace("KP_", ""))]))
	return plain


def everyKey(session, editor):
	"""Every numpad key with every modifier does what the key without a numpad does. The lines say what happened."""
	wrong = []
	for number, key in NUMPAD.items():
		for modifiers in MODIFIERS:
			state = editor.after(modifiers + key)
			where = (state["line"], state["column"])
			wanted = "+".join([*filter(None, modifiers.split("+")), MEANS[number]])
			lands = LANDS.get(modifiers.replace("shift+", "") + str(number))
			right = switched(state["keys"]) == [wanted] and (lands is None or where == lands)
			if modifiers == "" and number in (9, 3):
				right = right and (where[0] < 25 if number == 9 else where[0] > 35)
			if modifiers.startswith("shift+") and lands:
				right = right and bool(state["selected"])
			print(f"numpad {modifiers}{number}: the program got {state['keys']}, line {where[0]}, column {where[1]}, selected {len(state['selected'])} characters{'' if right else '  WRONG'}")
			if not right:
				wrong.append((modifiers + str(number), wanted, state["keys"], where))
	return wrong


@pytest.mark.parametrize("layout, route", ROUTES)
def test_everyKeyWithEveryModifier(start, layout, route):
	"""The author's "keys work test", and that the numpad reads again afterwards."""
	session = start(layout=layout, route=route)
	editor = Editor(session)
	before = session.run(GESTURES)
	if layout == "desktop":
		mark = session.mark()
		state = editor.after("KP_Up")
		assert state["keys"] == [] and (state["line"], state["column"]) == START, state
		print("In Linda's mode numpad 8 says", session.quiet(mark), "and the program gets nothing")
	toggle(session, "Windows")
	wrong = everyKey(session, editor)
	assert not wrong
	toggle(session, "NVDA")
	assert session.run(GESTURES) == before == []
	if layout == "desktop":
		state = editor.after("KP_Up")
		assert state["keys"] == [] and (state["line"], state["column"]) == START, state
	# And once more, as a person goes back and forth.
	toggle(session, "Windows")
	assert switched(editor.after("KP_Home")["keys"]) == ["Home"]
	toggle(session, "NVDA")
	assert session.run(GESTURES) == []
	session.end()


@pytest.mark.parametrize("layout, route", ROUTES[:3])
def test_theOtherKeysAndLinda(start, layout, route):
	"""Numpad 5, plus, times, divide and Enter are the program's in Windows mode, Linda+numpad is Linda+arrow, and what is said is right."""
	session = start(layout=layout, route=route)
	editor = Editor(session)
	toggle(session, "Windows")
	for key, typed in (("KP_Add", "+"), ("KP_Multiply", "*"), ("KP_Divide", "/"), ("KP_Subtract", "-"), ("KP_Enter", "\n"), ("KP_Begin", "")):
		state = editor.after(key)
		line = state["text"].split("Line 29, apples and pears\n")[1].split("\nLine 31")[0]
		print(f"{key}: the program got {state['keys']}, and the line is {line!r}")
		assert line == LINE[:12] + typed + LINE[12:], key
		if typed:
			editor.after("BackSpace", place=None)
	assert editor.ask("state")["text"].splitlines()[29] == LINE
	for key, words in (("KP_Down", "Line 31, apples and pears"), ("KP_Up", "Line 29, apples and pears"), ("KP_Home", "L"), ("KP_Left", "p"), ("KP_Right", "e")):
		editor.ask("place 30 12")
		session.quiet(session.mark(), 0.3)
		mark = session.mark()
		session.press(key)
		session.heard(words, since=mark)
		said = session.quiet(mark, 0.4)
		print(f"{key}: {said}")
		assert said == [words]
	if layout == "desktop":
		# Linda+Up reads the line, Linda+Down reads on from here, Linda+End reads the status bar.
		editor.ask("place 58 0")
		session.quiet(session.mark(), 0.3)
		mark = session.mark()
		session.press("Insert+KP_Up")
		session.heard("Line 58, apples and pears", since=mark)
		print("Linda+numpad 8:", session.quiet(mark))
		mark = session.mark()
		session.press("Insert+KP_Down")
		session.heard("Line 58", "Line 59", "Line 60", since=mark, timeout=20)
		print("Linda+numpad 2:", session.quiet(mark, 1.5))
		mark = session.mark()
		session.press("Insert+KP_End")
		session.wait(lambda: session.speech(mark), mark, "something about the status bar")
		print("Linda+numpad 1:", session.quiet(mark))
	session.end()


def test_itIsExplainedAndItsKeyIsFree(start):
	"""The author's "user help test"."""
	session = start()
	bound = session.run("""
		import addonHandler, inputCore
		result = {"version": next(a.version for a in addonHandler.getRunningAddons() if a.name == "numpadNavMode"), "keys": []}
		for category, scripts in inputCore.manager.getAllGestureMappings().items():
			for name, info in scripts.items():
				for gesture in info.gestures:
					if set(gesture.lower().partition(":")[2].split("+")) == {"nvda", "alt", "numpadplus"}:
						result["keys"].append([category, name, gesture, info.moduleName])
	""")
	print(bound)
	assert [key[3] for key in bound["keys"]] == ["globalPlugins.numpadNavMode"], "Alt+Linda+numpad plus belongs to something else as well"
	mark = session.mark()
	session.press("Insert+1", "alt+Insert+KP_Add", "Insert+1")
	print(session.heard("input help on", "Toggles the numpad between NVDA navigation and Windows navigation modes", "input help off", since=mark))
	toggle(session, "Windows")
	toggle(session, "NVDA")
	session.end()


def test_theGesturesOfThePersonStay(start):
	"""The author's "no stray gestures" and "no saved gestures" tests, with a gesture on a numpad key as well."""
	session = start()
	assert session.run(GESTURES) == []
	session.run("""
		import inputCore
		inputCore.manager.userGestureMap.add("kb:control+shift+f8", "globalCommands", "GlobalCommands", "dateTime")
		inputCore.manager.userGestureMap.add("kb:control+numpad7", "globalCommands", "GlobalCommands", "title")
		inputCore.manager.userGestureMap.save()
	""")
	own = session.run(GESTURES)
	file = session.settings / "gestures.ini"
	saved = file.read_text(encoding="utf-8")
	print(own, saved, sep="\n")
	assert len(own) == 2 and "numpad7" in saved and "f8" in saved
	editor = Editor(session)
	toggle(session, "Windows")
	assert switched(editor.after("control+KP_Home")["keys"]) == ["control+Home"]
	mark = session.mark()
	session.press("control+shift+F8")
	session.wait(lambda: session.speech(mark), mark, "the time")
	session.run("import inputCore\ninputCore.manager.userGestureMap.save()")
	inWindowsMode = file.read_text(encoding="utf-8")
	print("Saved while in Windows mode:", inWindowsMode, sep="\n")
	assert "kb:end" not in inWindowsMode and "f8" in inWindowsMode
	assert switched(editor.after("KP_End")["keys"]) == ["End"], "saving ended the Windows mode"
	toggle(session, "NVDA")
	now = session.run(GESTURES)
	print("Back in Linda's mode:", now)
	assert [one for one in own if "f8" in one[0]] == [one for one in now if "f8" in one[0]]
	assert not [one for one in now if one not in own], "gestures of the add-on were left over"
	print("The gesture on a numpad key is", "still there" if now == own else "LOST after saving in Windows mode")
	session.end()


def test_theGesturesOfThePersonWithoutSaving(start):
	session = start()
	session.run('import inputCore\ninputCore.manager.userGestureMap.add("kb:control+numpad7", "globalCommands", "GlobalCommands", "title")')
	own = session.run(GESTURES)
	toggle(session, "Windows")
	toggle(session, "NVDA")
	assert session.run(GESTURES) == own and len(own) == 1
	session.end()


def letters(text):
	"""The letters and digits of a text. Linda says "Num Lock" for "NumLock", nothing for an apostrophe, and a Thai or Chinese
	text in another form of Unicode; the voice of these tests is English and reads the full stop of Chinese by its name."""
	text = unicodedata.normalize("NFKD", text).casefold().replace("ideographic period", "")
	return "".join(sign for sign in text if unicodedata.category(sign)[0] in "LMN")


def heardInAnyForm(session, *parts, since, timeout=15):
	end = time.monotonic() + timeout
	while time.monotonic() < end:
		said = letters(" ".join(session.speech(since)))
		if all(letters(part) in said for part in parts):
			return
		time.sleep(0.1)
	raise AssertionError(f"not heard: {[part for part in parts if letters(part) not in said]}, but: {session.speech(since)}")


def openPanel(session, words=str):
	mark = session.mark()
	session.begin("""
		import gui, wx
		from globalPlugins import numpadNavMode
		wx.CallAfter(gui.mainFrame.popupSettingsDialog, gui.settingsDialogs.NVDASettingsDialog, numpadNavMode.NumpadNavModeSettings)
	""")
	heardInAnyForm(session, words("Numpad Nav Mode"), words("Start NVDA with the numpad set to Windows nav mode"), since=mark, timeout=20)
	print("The settings open:", session.quiet(mark))


@pytest.mark.parametrize("route", ("x11", "kernel"))
def test_settingsByKeysAndARestart(start, route):
	"""The three settings, worked by keys and heard, and what they do when Linda starts and ends."""
	session = start(route=route)
	assert session.run(NUM_LOCK) & 1 == 0
	openPanel(session)
	mark = session.mark()
	session.press("space")
	print(session.heard("checked", since=mark))
	mark = session.mark()
	session.press("Tab")
	print(session.heard("State of numlock when NVDA starts or profile loads", "combo box", "Do not change", since=mark))
	mark = session.mark()
	session.press("Down", "Down", gap=0.6)
	print(session.heard("Turn numlock off", "Turn numlock on", since=mark))
	mark = session.mark()
	session.press("Tab")
	print(session.heard("Initial numlock state is configuration profile dependent", "check box", "not checked", since=mark))
	session.press("Return")
	session.wait(lambda: session.conf("numpadNavMode", "startInWindowsMode"), mark, "the settings are kept")
	assert session.conf("numpadNavMode", "initialNumlockState") == 2
	assert session.run(NUM_LOCK) & 1 == 0, "Num Lock is for the next start"
	session.end()
	print((session.settings / "nvda.ini").read_text(encoding="utf-8").partition("[numpadNavMode]")[2][:200])
	session.close()

	again = start(session, app=False, route=route, first="")
	time.sleep(3)
	assert again.run("import globalVars\nresult = globalVars.numpadNavMode") == 0, "she did not start in Windows mode"
	editor = Editor(again)
	assert again.run(NUM_LOCK) & 1 == 1, "Num Lock was not turned on"
	state = editor.after("KP_Home")
	print("With Num Lock on, numpad 7 types", state["keys"])
	assert state["text"].splitlines()[29] == LINE[:12] + "7" + LINE[12:]
	editor.after("BackSpace", place=None)
	again.press("Num_Lock")
	time.sleep(0.5)
	assert again.run(NUM_LOCK) & 1 == 0
	assert switched(editor.after("KP_Home")["keys"]) == ["Home"]
	again.press("Num_Lock")
	time.sleep(0.5)
	assert again.run(NUM_LOCK) & 1 == 1
	again.end()
	time.sleep(0.5)
	if route == "x11":
		assert not numLockOn(), "Num Lock was not put back when Linda ended"
		print("Num Lock is off again after Linda ended")


def numLockOn():
	from Xlib import X, display

	connection = display.Display()
	try:
		return bool(connection.screen().root.query_pointer().mask & X.Mod2Mask)
	finally:
		connection.close()


def setNumLock(on):
	"""Before Linda starts, or after her end, as the person or the computer's start leaves it."""
	from keySession import Keyboard

	if numLockOn() != on:
		keyboard = Keyboard()
		keyboard.press("Num_Lock")
		keyboard.close()
	assert numLockOn() == on


@pytest.fixture
def numLockOffAfterwards():
	"""First among the fixtures of a test, as Linda puts Num Lock back when she ends, and must have ended before this does."""
	setNumLock(False)
	yield
	setNumLock(False)


@pytest.mark.parametrize("route", ("x11", "kernel"))
def test_numLockIsTurnedOffAtTheStart(numLockOffAfterwards, start, route):
	"""The other way: Num Lock is on before Linda starts, and she turns it off, and on again at her end."""
	setNumLock(True)
	session = start(route=route, more="[numpadNavMode]\ninitialNumlockState = 1\nstartInWindowsMode = True")
	print(numLockOn(), session.run(NUM_LOCK), [line for line in session.log.split("\n") if "umlock" in line or "No key" in line])
	assert not numLockOn() and session.run(NUM_LOCK) & 1 == 0
	editor = Editor(session)
	assert switched(editor.after("KP_Home")["keys"]) == ["Home"]
	session.end()
	time.sleep(0.5)
	if route == "x11":
		assert numLockOn(), "Num Lock was not put back when Linda ended"


@pytest.mark.parametrize("chosen", (0, 1, 2))
@pytest.mark.parametrize("before", (False, True))
@pytest.mark.parametrize("route", ("x11", "kernel"))
def test_numLockAtTheStart(numLockOffAfterwards, start, route, before, chosen):
	"""Whatever Num Lock was, it is what the person chose: 0 leaves it, 1 turns it off, 2 turns it on."""
	setNumLock(before)
	session = start(route=route, more=f"[numpadNavMode]\ninitialNumlockState = {chosen}")
	time.sleep(1)
	print(f"{route}: Num Lock was {before}, chosen {chosen}, now {numLockOn()}")
	assert numLockOn() == (before if chosen == 0 else chosen == 2)
	session.end()


@pytest.mark.parametrize("before", (False, True))
def test_profiles(numLockOffAfterwards, start, before):
	"""Num Lock follows the configuration profile, where that is chosen."""
	setNumLock(before)
	session = start(more="[numpadNavMode]\nprofilesUseInitialNumlockState = True")
	session.run("""
		import config
		config.conf.createProfile("numbers")
		config.conf.manualActivateProfile("numbers")
		config.conf["numpadNavMode"]["initialNumlockState"] = 2
		config.conf.manualActivateProfile(None)
		config.conf["numpadNavMode"]["initialNumlockState"] = 1
	""")
	for name, wanted in (("numbers", 1), (None, 0), ("numbers", 1), (None, 0)):
		session.run(f"import config\nconfig.conf.manualActivateProfile({name!r})")
		time.sleep(0.6)
		print(name, numLockOn(), session.run(NUM_LOCK), [line for line in session.log.split("\n") if "umlock" in line or "No key" in line][-6:])
		assert numLockOn() == wanted, name
		print(f"Profile {name or 'normal configuration'}: Num Lock {'on' if wanted else 'off'}")
	session.end()


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Numpad page</title></head><body>
<h1>Top of the page</h1><p>First words here.</p><p>Second words here.</p><p>The very last words.</p></body></html>"""


def test_onAPage(start, desktop, tmp_path):
	"""In browse mode the numpad's arrows, Home and End read the page as the other arrows do."""
	session = start(route="kernel")
	page = tmp_path / "page.html"
	page.write_text(PAGE, encoding="utf-8")
	mark = session.mark()
	startFirefox(desktop, page.as_uri())
	session.heard("Numpad page", since=mark, timeout=60)
	time.sleep(2)
	toggle(session, "Windows")
	for key, words in (
		("control+KP_Home", "Top of the page"), ("KP_Down", "First words here."), ("KP_Down", "Second words here."),
		("KP_Up", "First words here."), ("KP_Right", "i"), ("control+KP_Right", "words"), ("KP_End", "dot"), ("KP_Home", "F"),
		("control+KP_End", "The very last words."),
	):
		mark = session.mark()
		session.press(key)
		session.heard(words, since=mark)
		print(f"{key}: {session.quiet(mark, 0.4)}")
	session.end()


#: Every language Linda has messages in, but English, in four groups that are tested at the same time.
LANGUAGES = sorted(path.parent.parent.name for path in Path("source/locale").glob("*/LC_MESSAGES/nvda.po"))
WORDS = (
	"Numpad Nav Mode", "Start NVDA with the numpad set to Windows nav mode", "State of numlock when NVDA starts or profile loads",
	"Do not change", "Turn numlock off", "Turn numlock on", "Initial numlock state is configuration profile dependent",
	"Toggles the numpad between NVDA navigation and Windows navigation modes.", "Numpad mode {}.",
)


def test_allLanguagesOfLindaHaveAllWords():
	"""No message is left in English in any of them."""
	assert len(LANGUAGES) > 60, LANGUAGES
	lacking = {}
	for language in LANGUAGES:
		words = gettext.translation("nvda", ADDON / "locale", [language], fallback=True).gettext
		if english := [word for word in WORDS if words(word) == word]:
			lacking[language] = english
	print(len(LANGUAGES), "languages")
	assert not lacking


@pytest.mark.parametrize("language", [pytest.param(language, id=f"{language}-group{n % 4}") for n, language in enumerate(["en", *LANGUAGES])])
def test_manyLanguages(start, language):
	"""Its words come in the language of Linda: when the mode changes, in the help for its key, in its settings, and in its name."""
	words = gettext.translation("nvda", ADDON / "locale", [language], fallback=True).gettext
	assert (words("Do not change") == "Do not change") is (language == "en")
	session = start(more=f"[general]\nlanguage = {language}")
	for mode in ("Windows", "NVDA"):
		mark = session.mark()
		session.press("alt+Insert+KP_Add")
		heardInAnyForm(session, words("Numpad mode {}.").format(words(mode)), since=mark)
		print(language, session.quiet(mark, 0.4))
	facts = session.run("""
		import addonHandler, inputCore
		from globalPlugins import numpadNavMode
		addon = next(a for a in addonHandler.getRunningAddons() if a.name == "numpadNavMode")
		described = [info.displayName for scripts in inputCore.manager.getAllGestureMappings().values() for info in scripts.values() if info.moduleName == "globalPlugins.numpadNavMode"]
		result = [addon.manifest["summary"], numpadNavMode.NumpadNavModeSettings.title, described, addon.getDocFilePath()]
	""")
	print(facts)
	assert facts[0] == facts[1] == words("Numpad Nav Mode")
	assert facts[2] == [words("Toggles the numpad between NVDA navigation and Windows navigation modes.")]
	assert (ADDON / "doc" / language).is_dir() is facts[3].endswith(f"/{language}/readme.html")
	mark = session.mark()
	openPanel(session, words)
	session.press("Tab")
	heardInAnyForm(session, words("State of numlock when NVDA starts or profile loads"), words("Do not change"), since=mark)
	session.press("Tab")
	heardInAnyForm(session, words("Initial numlock state is configuration profile dependent"), since=mark)
	session.press("Escape")
	# In Linda's own Kurdish the menu item for her guide is only "&", which the window library complains of.
	# In Chinese she looks for a library that cuts sentences into words, which she does not have on Linux yet, and logs that.
	session.end(ignoring=("stderr",) if language == "kmr" else (), allowed=("cppjieba",) if language.startswith("zh") else ())
