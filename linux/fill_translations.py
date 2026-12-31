#!/usr/bin/env python3
# Copyright (C) 2026 Josh Kennedy
# This file is covered by the GNU General Public License version 2, or, at your option, any later version.
"""Puts the translations of linux/translations.txt into the add-on's own files, wherever the authors have none yet.

  python3 linux/fill_translations.py linux/translations.txt addon/locale

It is run in the folder the package is built in, before the add-on's own build. It stops when a message is not in the add-on any
more, so that a new version of the add-on cannot lose its translations without a word.
"""

import ast
import json
import re
import sys
from pathlib import Path


def table(path):
	"""The twelve lines of each language."""
	languages = {}
	for line in path.read_text(encoding="utf-8").splitlines():
		if heading := re.fullmatch(r"\[(\w+)\]", line):
			lines = languages[heading[1]] = []
		elif line and not line.startswith("#"):
			lines.append(line)
	for language, lines in languages.items():
		if len(lines) != 12:
			sys.exit(f"{path}: {language} has {len(lines)} lines and not twelve")
		if "-" != lines[8] and lines[8].count("{}") != 1:
			sys.exit(f"{path}: {language} needs one {{}} in its ninth line")
	return languages


def messages(lines):
	"""The ten messages of the twelve lines: the last three are one, the add-on's description."""
	return [*lines[:9], "\n".join(lines[9:])]


def entries(text):
	"""Where each message of a .po file is: (its English text, its translation, is it only a guess, start and end of its msgstr)."""
	string = r'(?:[ \t]*"(?:[^"\\\n]|\\.)*"[ \t]*\n?)+'
	for found in re.finditer(rf"((?:^#(?!~).*\n)*)^msgid ({string})^msgstr ({string})", text, re.MULTILINE):
		english, translated = ("".join(ast.literal_eval(part) for part in re.findall(r'"(?:[^"\\\n]|\\.)*"', found[n])) for n in (2, 3))
		yield english, translated, bool(re.search(r"^#,.*\bfuzzy\b", found[1], re.MULTILINE)), found.span(3), found.span(1)


def fill(path, wanted):
	"""How many messages were put in."""
	text = path.read_text(encoding="utf-8")
	if not text.endswith("\n"):
		text += "\n"
	there = {english: rest for english, *rest in entries(text)}
	if missing := [english for english in wanted if english not in there]:
		sys.exit(f"{path}: not a message of the add-on: {missing}")
	changes = []
	for english, translated in wanted.items():
		theirs, guess, (start, end), (above, under) = there[english]
		if translated in ("-", "-\n-\n-") or theirs and not guess:
			continue
		changes.append((start, end, json.dumps(translated, ensure_ascii=False) + "\n"))
		if guess:
			changes.append((above, under, "".join(line + "\n" for line in text[above:under].splitlines() if not line.startswith("#,"))))
	for start, end, new in sorted(changes, reverse=True):
		text = text[:start] + new + text[end:]
	path.write_text(text, encoding="utf-8", newline="\n")
	return len(changes)


def main():
	languages = table(Path(sys.argv[1]))
	english = messages(languages.pop("en"))
	for language, lines in languages.items():
		path = Path(sys.argv[2], language, "LC_MESSAGES", "nvda.po")
		print(f"{language}: {fill(path, dict(zip(english, messages(lines), strict=True)))} messages put in")


if __name__ == "__main__":
	if len(sys.argv) != 3:
		sys.exit("usage: fill_translations.py TRANSLATIONS LOCALE")
	main()
