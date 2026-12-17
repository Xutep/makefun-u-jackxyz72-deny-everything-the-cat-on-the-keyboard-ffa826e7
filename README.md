# Wasn't Me! (Paw Still on the J Key)

[![make.fun competition](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![make.fun rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/Xutep/makefun-u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![make.fun reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/Xutep/makefun-u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

Entry for the make.fun bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7).

`main.py` is a stdlib-only, fully deterministic procedural drawing program.
It renders a close-up cartoon at 2x supersampling — an orange tabby caught
sitting on a keyboard, halo slipping, one paw thrown up in denial and the
other still mashing the glowing J key (its keycap popped clean off), while
the monitor behind it glows with the ASDFGHJKL gibberish it just typed —
then box-downsamples and writes a 1024x1024 PNG to `/output/entry.png`
(or `./entry.png` when `/output` does not exist). No network, no external
assets; every run produces byte-identical output.

Run it with:

```sh
python3 -P -s main.py
```
