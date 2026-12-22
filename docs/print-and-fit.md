# Roman Rows print and fit

![](../renders/roman-rows-divider.png)

[Download the illustrated print guide (PDF)](roman-rows-print-guide.pdf).

| Piece | Body diameter | Vertical opening | Opening as a share of body diameter |
|---|---:|---:|---:|
| Small | 36 mm | 10 mm | 27.8% |
| Medium | 44 mm | 13 mm | 29.5% |
| Large | 52 mm | 16 mm | 30.8% |

The openings are Exact Boolean cuts through the hemispherical dome. Each opening has a straight vertical wall up to the spherical surface. Inside, each roof tapers at up to 42° from vertical and ends at the opening. In the Blender file, open **Nesting Inspection** to inspect the three stacked rims from above. The sharp line where the dome meets the bore tapers below the nominal 2.0 mm wall threshold locally. This is the edge to inspect on a test print.

## Bambu Studio project

Open **Roman Rows - P1S.3mf** as a project. It uses the Bambu Lab P1S 0.4 mm nozzle preset, Textured PEI Plate, and Bambu PLA Basic. Match the saved colors to your loaded filament before sending each plate to print.

| Plate | Filament | Parts | Layer height | Walls |
|---|---|---:|---:|---:|
| Red Player Pieces | Red PLA | 9 | 0.16 mm | 4 |
| Blue Player Pieces | Blue PLA | 9 | 0.16 mm | 4 |
| Black Board Sticks | Black PLA | 4 | 0.20 mm | 2 |

Supports are off on all three plates.

## Raw STLs

- For the first fit test, print one each of **piece_small.stl**, **piece_medium.stl**, and **piece_large.stl** with the open bases on the bed. Start with a 0.4 mm nozzle, 0.16 mm layers, four walls, 15% infill, and supports off.
- For the full set, print **plate_one_player_9_pieces.stl** once per player color. It contains three of each size in a 164 × 140 mm layout.
- Use **plate_4_board_sticks.stl** for the matching rails. Their notches are 64 mm apart, yielding 56 mm clear between neighboring rails. The sticks are 140 mm long. Print them notches up at 0.20 mm with supports off.
- Each adjacent pair has 1.2 mm nominal radial clearance at the straight walls. Check the fit and the appearance of the cut edge on your printer before committing to both full plates.
