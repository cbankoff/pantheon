# Roman Rows print and fit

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
| Stone Board Rails | Dark gray PLA | 2 lower, 2 upper | 0.16 mm | 3 |

Supports are off on all three plates.

## Assemble the stone board

The rails are **240 × 14 × 14 mm**. The grid has a **100 mm pitch** and **86 mm clear** between neighboring rails. The staggered capstones and flat bases are modeled into the geometry.

1. Set the two lower rails parallel with their peaked joints facing up.
2. Set the two upper rails across them with their peaked notches facing down. Rotate one rail from each pair 180° in the plane of the board if you want the stone patterns to face opposite ways.
3. Seat the four crossings by hand. All four flat bases should touch the table.

The upper notches have sloped roofs that close at a peak. The board plate was test-sliced on a P1S with supports off. Check first-layer adhesion and the physical joint fit on your first print.

## Raw STLs

- For the first fit test, print one each of **piece_small.stl**, **piece_medium.stl**, and **piece_large.stl** with the open bases on the bed. Start with a 0.4 mm nozzle, 0.16 mm layers, four walls, 15% infill, and supports off.
- For the full set, print **plate_one_player_9_pieces.stl** once per player color. It contains three of each size in a 164 × 140 mm layout.
- Use **plate_2_lower_2_upper_stone_rails.stl** to print the board on one plate. The layout is 240 × 74 mm. For a replacement, choose **stone_board_lower_slots_up.stl** or **stone_board_upper_slots_down.stl**. Print both types on their flat bases at 0.16 mm with three walls and supports off.
- Each adjacent pair has 1.2 mm nominal radial clearance at the straight walls. Check the fit and the appearance of the cut edge on your printer before committing to both full plates.
