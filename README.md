# Roman Rows

Roman Rows is a two-player game like tic-tac-toe. Larger pieces can cover smaller ones. Get three visible pieces in a row to win.

![Red and blue open-top nesting pieces around a black board](renders/midgame.png)

## Print the set

The print bundle includes editable Bambu Studio projects for the A1 mini 0.4 mm nozzle and raw STLs. Look under [Releases](https://github.com/cbankoff/pantheon/releases) for published bundles. Local copies are in **dist/Bambu Studio** and **dist/STL**.

| File | Quantity | Settings |
|---|---|---|
| `plate_one_player_9_pieces.stl` | Once in red and once in blue | 0.16 mm layers, four walls, supports off |
| `plate_4_board_sticks.stl` | Once in black | 0.20 mm layers, notches up, supports off |

Each player plate has three Small, three Medium, and three Large pieces. It occupies 164 × 140 mm and was sliced on a 180 mm bed using a 0.4 mm nozzle. The individual STLs are included for test prints and replacements.

## Documentation

- [Game rules](docs/rules.md)
- [Print settings and fit notes](docs/print-and-fit.md)
- [Build and release guide](docs/build-and-release.md)

Open the [Blender model](models/roman-rows.blend) to see the assembled game, print plates, or nested pieces.
