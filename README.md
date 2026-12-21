# Nesting Tic-Tac-Toe

A two-player FDM-printable game with three sizes of nesting pieces and a hand-assembled half-lap grid. Larger pieces can cover smaller ones in the same square. Circular openings at the top let players see the nested pieces from above.

![Red and blue open-top nesting pieces around a black board](renders/midgame.png)

## Print the set

Download the STL ZIP from [Releases](https://github.com/cbankoff/pantheon/releases). In the local project folder, the ready-to-print files are in **dist/STL**.

| File | Quantity | Settings |
|---|---|---|
| `plate_one_player_9_pieces.stl` | Once in red and once in blue | 0.16 mm layers, four walls, supports off |
| `plate_4_board_sticks.stl` | Once in black | 0.20 mm layers, notches up, supports off |

Each player plate has three Small, three Medium, and three Large pieces. It occupies 164 × 140 mm and was sliced on a 180 mm bed using a 0.4 mm nozzle. The individual STLs are included for test prints and replacements. See [print settings and fit notes](docs/print-and-fit.md).

## Project layout

- [models/nesting-tic-tac-toe.blend](models/nesting-tic-tac-toe.blend) is the approved model. Open **Assembled Preview**, **Print Plates**, or **Nesting Inspection** from Blender’s scene dropdown.
- [models/studio-template.blend](models/studio-template.blend) is the source scene for the geometry builder and contains the studio, materials, cameras, and assembly layout.
- [scripts/](scripts/) contains the Blender geometry, studio, and camera scripts plus the print packager.
- [renders/](renders/) contains the [midgame view](renders/midgame.png), [oculus detail](renders/oculus-detail.png), and [top-down nesting view](renders/nested-openings.png).
- **dist/** holds generated files and release ZIPs. **archive/** holds earlier local iterations. Both folders are ignored by Git.

## Regenerate the model

Run with Blender 5.2 from the repository root. On macOS, use `/Applications/Blender.app/Contents/MacOS/Blender` in place of `blender` if needed.

```sh
blender --background models/studio-template.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/build_open_top.py
```

This writes an editable Blender file and six STLs under **dist/rebuild/**. Add `-- --inspection` to render the nesting and oculus inspection views as well. After verifying a new build, copy its STLs into **dist/STL** to prepare an updated release package.

## Package a release

Place the six verified STLs in **dist/STL**, then run:

```sh
python3 scripts/package_prints.py
```

Attach **dist/nesting-tic-tac-toe-stls.zip** to the GitHub release. The ZIP contains the two plates, four individual STLs, and the print notes. [GitHub’s guidance on distributing large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github#distributing-large-binaries)
