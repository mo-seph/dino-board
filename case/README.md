# The printed case

A cover for the parts side of the board, with a mosasaur's face sculpted on it. First draft 2026-11-30;
second version 2026-12-08, after the owner printed the first and tried it on a board; third version
2026-12-11, after the owner printed the second (see the end). **The third version has not been printed.**

| File | What it is |
|---|---|
| `dino_case.stl` | The case in one piece, ready to slice. 230 x 76 x 18 mm, 27 cm3 (about 34 g printed solid) |
| `dino_case.3mf` | The same case as one object in three parts (body, eye, LED strip), for three colours |
| `dino_case_body.stl`, `_eye.stl`, `_leds.stl` | The same three parts as separate files that fit together as they are |
| `make_case.py` | Makes everything: sculpts the outer surface, runs OpenSCAD, checks the fit, draws the pictures |
| `case.scad` | The OpenSCAD model: outline, rim, hollow, bosses, pockets, holes |
| `board.json` | What the case needs to know about the board, written by `tools/case_board.py` |
| `pictures/` | The face, the model from outside and inside, the three colour parts, a plan of the hollow, and cuts through it with the parts drawn in |

## What it does

- **Face.** Head on the right as you look at the case. Raised eyeball with a slit pupil under a brow, a mouth
  line with the lower jaw set 0.9 mm lower, 11 teeth standing up to 0.5 mm proud, scales along the back,
  finger bones in the flippers. The body swells in a long dome to 15.6 mm above the board over the cell.
- **Rim.** Goes 2.0 mm past the board's edge all round and comes down 2.4 mm beside it (the owner's figure,
  2026-11-30), so the board's 1.6 mm edge is covered and the rim stands 0.8 mm proud of the bare face.
  0.3 mm gap round the board. The board's edge rests on a ledge 1.8 mm wide wherever no part is in the way.
- **Tail.** The case covers the whole tail and the lower lobe of its fin. It ends on a straight line across
  the upper lobe, 10 mm from the temperature sensor (`tail_gap` in `P`), so only that lobe's tip sticks out.
- **Fixing.** A boss at each of the board's two holes takes an M2 heat-set insert: hole 3.2 mm across and
  4.2 mm deep. The body's boss is 7.2 mm across (2.0 mm of wall); the snout's is 6.4 mm, because RESET's
  button is 4.1 mm from that hole. Each widens by 2.5 mm at 45 degrees where it meets the roof, cut back
  wherever a part or the cell is in the way. Screws go in from the bare face: **M2 x 5** (an M2 x 6 would
  bottom out).
- **Spine LEDs.** Each of the 18 has its own pocket with 0.6 mm of wall beside it and 0.6 mm over it. The
  pocket also has a 0.6 mm floor beside the board's edge, which is the part that glows when you look at the
  bare face. Between pockets the board's edge rests on a tab, which also keeps the lights apart.
- **Eye.** The wall over the eye LED thins smoothly to 0.6 mm in the middle of the eyeball and is back to
  the roof's 1.4 mm at the eyeball's edge, with a tube round the LED so the light stays in the eye. Under
  the slit pupil it stays thick (1.9 mm with the raised slit), so the slit shows dark when the eye is lit.
  No wall of the eye is thinner than 0.75 mm measured sideways (`eye_min` in `P`).
- **Buttons.** A 2.0 mm hole over RESET (nearer the eye) and BOOT (nearer the nose), each with a tube down to
  just above the button so a pin cannot miss.
- **Other openings.** A 2.2 mm nostril over the light sensor. Nothing over the buzzer.
- **USB.** A hole 13 x 7.5 mm through the full 2 mm wall, open at the bottom, big enough for a plug's whole
  moulding (12.35 x 6.5 mm at most, by the USB-C standard, from memory), so the plug reaches the socket
  whatever the wall does. The wall there is 7.6 mm tall, and behind it the case is solid above the socket
  and the switch.
- **Switch.** An open notch 8 mm wide and 2.6 mm tall above the board, wider and taller at the outside face.
  The knob stands in it: 1 mm past the board's edge, 1 mm inside the case's outer face.
- **Battery.** For the owner's cell, 9.1 x 19.5 x 32 mm, lying in the middle of the body with its wires
  towards the tail. Held by six holders that hang from the roof to 0.5 mm above the board, 0.5 mm clear of
  the cell: one along the spine side (26 mm long, 8 mm thick), two on the belly side (3.75 mm thick, 10 and
  12 mm long: parts stop them being thicker), one at the head end (5 x 14 mm) and one at each corner of the
  tail end, clear of the plug, its wires and solder jumper SJ1. Each has a buttress on the side away from
  the cell, leaning out at 30 degrees from upright until it meets the roof, starting 2 mm above the board
  (4 mm on the belly side, above the USB socket), so a holder is 8 mm or more thick where it joins the
  roof. Two bars across the roof sit 0.3 mm above the cell. Two webs join the belly-side holders to the
  belly wall, one each side of the USB hole; the one at X = 133.8 backs the pillar between the USB hole and
  the switch.
- **Click fit.** Ridges on the inside of the rim, just under the board's bare face, overlap the board's
  edge by 0.2 mm (`click` in `P`): 18 mm long with 10 mm gaps, wherever there is no spine LED or belly
  opening. Most of the spine side has none: the LED pockets are in the way.

## Printing

Rim on the bed, face up, as modelled. The hollow needs **supports** (from the bed only is enough): its
ceiling, the ledge the board rests on, the bosses and the cell's holders all hang 2.4 mm or more above the
bed. A brim helps: only the rim and the LED pocket floors touch the bed. 0.2 mm layers will do; finer
layers show the face better.

**Colours.** The spine LEDs and the eye need white (or clear) plastic over them; the rest can be any
colour. `dino_case.3mf` is one object with three parts: `body`, `eye` (the eyeball without its slit, which
belongs to the body so that it prints dark) and `leds` (one strip along the spine, the full height of the
case, over all 18 LEDs and 0.8 mm past their pockets). Give each part its filament in the slicer. If the
slicer will not take the 3MF as one object, load the three `dino_case_*.stl` files together and answer yes
when it asks whether they are parts of one object. **Not opened in a slicer by the assistant.** For one
colour, or a colour change by layer height, use `dino_case.stl` as before.

## Making it again

    python3 case/make_case.py            # about 30 seconds
    python3 case/make_case.py --surface  # only the face and its picture, for sculpting

Needs OpenSCAD (a 2024 or later build, for its fast engine), numpy, scipy and matplotlib. The sizes are in `P`
at the top of `make_case.py`; the face is sculpted in `surface()`. If the board changes, run
`$KPY tools/case_board.py` first (KiCad's Python).

## What has been checked, and what has not

Checked by `make_case.py` every time it runs:

- The case against the board, every part as a block 0.15 mm bigger than its body, and the 9.1 x 19.5 x 32 mm
  cell: nothing touches.
- The STL read back: every edge shared by exactly two triangles (a few dozen triangles of no area, from rounding
  in the file, are ignored as slicers ignore them).
- Least air over a part: 0.3 mm over the spine LEDs, by design; 0.5 mm or more everywhere else.

Looked at by the assistant: the pictures in `pictures/`, including the four cuts in `sections.png` and the
plan of the hollow in `plan.png` (after the owner found two spikes of solid at the flipper roots and the
switch recess cutting into the front flipper's rim, 2026-11-30: all three fixed).

Changed on 2026-12-08, from the owner's print of the first version (his words in quotes):

- "battery holding parts were completely flimsy": thin ribs replaced by the blocks and roof bars above.
- "the mouth over the buzzer is not really necessary": removed.
- USB hole "half a millimetre or so further towards the board", and the wall round USB and switch "rather
  flimsy": the set-back skin (0.6 mm) is gone; the hole is now plug-sized through the full wall.
- "the switch is not really accessible": the open notch.
- The swelling for a thick cell "too much of a rectangular section": the long dome.
- "the case should go all the way to the tail, and just stop around 10mm from the temperature sensor".
- "a bit of a click fit": the ridges (short bumps at first; lengthened the same day at his word). The owner means to make the rim taller himself (`rim_below`).

Changed on 2026-12-11, from the owner's prints of the second version (his words in quotes):

- "the battery holder ribs snap off": the buttresses, the spine side's two holders made one, 8 mm thick.
- "the screw holes need to be more solid - a wider diameter - and also chamfered out where they meet the
  case": wider bosses that flare into the roof.
- "the eyeball has some very thin bits around the edge that often don't print as solid": the thin window
  used to be the outer surface moved straight down 0.6 mm inside an upright cylinder, which left rings and
  crescents 0.2 mm wide where the surface is steep. Its ceiling is now a surface of its own, worked out so
  that nothing is thinner than 0.75 mm sideways (`eye_solid` in `make_case.py`). Looked at by the
  assistant layer by layer, before and after: the thinnest ring is now about 0.9 mm.
- Separate parts for the eye and the LEDs, for colouring: the 3MF and the three STL files.

Not checked:

- **This version has not been printed**: the buttresses and wider bosses against a real board (the fit
  check passes), how the new eye prints and how evenly it glows (the thin part is now smaller: mostly the
  two halves either side of the slit), and the three-part file in a slicer. From the second version, still
  untried by the assistant: the click ridges' grip, the notch against a real fingertip, the USB hole
  against real cables.

- **Part heights** are from datasheets for the module (2.4), the battery connector (5.5) and the two kinds
  of LED (2.0, 1.1). The rest are package sizes from memory, rounded up; the buttons are taken as 1.6 mm.
- **The insert holes**: 3.2 mm is the owner's estimate for M2 inserts, not tried.
- The board's real outline against the 0.3 mm gap (JLCPCB's routing tolerance is about 0.2 mm).
- The light sensor sees out through a 2.2 mm hole about 3 mm above it: a narrow view.
- Screws near the compass: the nearer boss is 44 mm from it. Brass inserts and stainless screws are safest.
