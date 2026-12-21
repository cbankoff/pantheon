# Nesting Tic-Tac-Toe

A two-player FDM-printable game with three sizes of nesting pieces and a hand-assembled half-lap grid. Larger pieces can cover smaller ones in the same square. Circular openings at the top let players see the nested pieces from above.

![Red and blue open-top nesting pieces around a black board](renders/midgame.png)

## Print the set

Download the STL ZIP from [Releases](https://github.com/cbankoff/pantheon/releases). In the local project folder, the ready-to-print files are in **dist/STL**.

| File | Quantity | Settings |
|---|---|---|
| `plate_one_player_9_pieces.stl` | Once in red and once in blue | 0.16 mm layers, four walls, supports off |
| `plate_4_board_sticks.stl` | Once in black | 0.20 mm layers, notches up, supports off |

Each player plate has three Small, three Medium, and three Large pieces. It occupies 164 × 140 mm and was sliced on a 180 mm bed using a 0.4 mm nozzle. The individual STLs are included for test prints and replacements.

## Documentation

- [Game rules](docs/rules.md)
- [Print settings and fit notes](docs/print-and-fit.md)
- [Build and release guide](docs/build-and-release.md)

Open the [Blender model](models/nesting-tic-tac-toe.blend) to see the assembled game, print plates, or nested pieces.
