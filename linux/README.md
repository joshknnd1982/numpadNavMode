# Numpad Nav Mode for Linda, on Sona Linux

Some keyboards have a numpad but no Home, End, Page Up and Page Down of their own. The screen reader uses the numpad to read, so
those keys are missing. With this add-on, one key press turns the numpad into Home, End, Page Up, Page Down and the arrows, and
the same key press turns it back.

It is the same add-on that runs in NVDA on Windows. Linda, the screen reader of Sona Linux, is NVDA's own source brought to
Linux.

## Put it into Linda

1. Install the package `numpad-nav-mode-linda`.
2. Open the applications menu and start "Add Numpad Nav Mode to Linda". A small window says what was done. Press Enter to close
   it.
3. Restart Linda: press Linda+Q, choose Restart, and press Enter.

In a terminal, `numpad-nav-mode-linda-setup` does the same as the menu entry, and says it there.

After an update of the package, do steps 2 and 3 again. An add-on belongs to one person, so everybody who uses the computer
does this for themselves.

## Use it

The Linda key is Insert, or Caps Lock where you chose it. Num Lock must be off.

Press Alt+Linda+Numpad Plus. You hear "Numpad mode Windows." Now the numpad is this:

- 7: Home
- 1: End
- 9: Page Up
- 3: Page Down
- 8, 2, 4 and 6: the arrows up, down, left and right
- 5, plus, times, divide and Enter: what they are without a screen reader

All of them work with Shift, Control, and Shift+Control. With the Linda key they are Linda's commands for those keys. For
example, Linda+Numpad 8 is Linda+Up Arrow, which reads the line.

Press Alt+Linda+Numpad Plus again. You hear "Numpad mode NVDA." The numpad reads for Linda again. NVDA in that message is Linda.

## Languages

The add-on speaks the language you chose for Linda, in all 63 of her languages.

The add-on's own translators made thirteen of them: Bulgarian, Chinese (simplified), Finnish, French, Galician, German,
Portuguese (Brazil and Portugal), Romanian, Russian, Spanish, Turkish and Ukrainian. The other fifty, and a few sentences that
were still English in the thirteen, were written by Claude, an AI, for this package. They use the words of Linda's own
translations for the numpad and for Num Lock, but no native speaker has checked them. The less common a language is, the more
likely are mistakes. If something is wrong, please correct it in the file `linux/translations.txt`, and send that as a pull
request to https://github.com/joshknnd1982/numpadNavMode.

The guide inside the add-on is in English for most languages.

## Settings

Open Linda's menu with Linda+N, then Preferences, then Settings, and choose the category Numpad Nav Mode.

- "Start NVDA with the numpad set to Windows nav mode": Linda starts with the numpad as Home, End and so on. Check this if your
  keyboard has no such keys.
- "State of numlock when NVDA starts or profile loads": leave Num Lock alone, turn it off, or turn it on. When Linda ends, Num
  Lock is put back as it was.
- "Initial numlock state is configuration profile dependent": Num Lock also changes when a configuration profile starts.

## Take it out

Start "Add Numpad Nav Mode to Linda" again, press Tab to come to "Take Numpad Nav Mode out of Linda", and press Space. Or run
`numpad-nav-mode-linda-setup --remove`.

A Numpad Nav Mode that you put into Linda in another way is not touched without asking. If you say yes, the copy that was there
is kept in another folder, and the message says where.

## What was tested, and what was not

In a real Linda on a desktop without a screen, every numpad key was pressed with no modifier, with Shift, with Control and with
both, and the program with the text wrote down which keys it got and where the cursor went. This was done with the desktop and the
laptop layout, and in both ways in which Linda can get the keys. The settings, configuration profiles, Num Lock, a page in Firefox,
the messages in every language of Linda, and the small window with Linda and with Orca were tested too.

Not tested: a real keyboard and a laptop's own numpad keys behind Fn.

## Who made it

Numpad Nav Mode was written by Luke Davis of Open Source Systems, Ltd., and is maintained by Luke Davis and Joseph Lee, with
translations by many people. Its home is https://github.com/opensourcesys/numpadNavMode. Their translations are not changed here,
and the program is changed in one thing: it asks the display whether Num Lock is on, because Linda does not know that until the
first key is pressed. Josh Kennedy brought it to Linda. It is free software under the GNU General Public License, version 2 or, at your
option, any later version.
