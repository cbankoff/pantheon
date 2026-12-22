# Roman Rows file index

![](../renders/roman-rows-divider.png)

All paths are relative to the repository root. Use the file links to open the tracked files on GitHub.

## Documentation

| File | Repository path | Description |
|---|---|---|
| [README](../README.md) | `README.md` | Project front page with the game render, full rules, and animated example turn. |
| [File index](file-index.md) | `docs/file-index.md` | This list of tracked files and the locations of local print exports. |
| [Rules link](rules.md) | `docs/rules.md` | Directs readers to the full rules on the project front page. |
| [One-page print guide](roman-rows-print-guide.pdf) | `docs/roman-rows-print-guide.pdf` | Illustrated US Letter PDF covering the P1S plates, board assembly, and nesting fit test. |
| [Print and fit notes](print-and-fit.md) | `docs/print-and-fit.md` | Detailed P1S settings, STL orientations, part dimensions, and fit checks. |
| [Build and release guide](build-and-release.md) | `docs/build-and-release.md` | Instructions for regenerating the Blender model and guides, versioning, creating a ZIP, and uploading it to GitHub Releases. |

## Blender files

| File | Repository path | Description |
|---|---|---|
| [Roman Rows](../models/roman-rows.blend) | `models/roman-rows.blend` | Production model with the open-top pieces, 240 mm stone rails, print plates, and inspection scenes. |
| [Studio template](../models/studio-template.blend) | `models/studio-template.blend` | Input scene for rebuilding the approved model, with the assembly layout, materials, lights, and cameras. |

## Renders and animation

| File | Repository path | Description |
|---|---|---|
| [Midgame render](../renders/midgame.png) | `renders/midgame.png` | Three-quarter view of the red and blue pieces on the stacked-stone board. |
| [Kid’s-eye view](../renders/kid-pov.png) | `renders/kid-pov.png` | Low close-up across the stone rails and playing pieces. |
| [High overview](../renders/high-overview.png) | `renders/high-overview.png` | Steep three-quarter view showing the full board and reserves. |
| [Stone rail detail](../renders/stone-board-detail.png) | `renders/stone-board-detail.png` | Close-up of the staggered capstones and complementary peaked joints. |
| [Overview illustration](../renders/roman-rows-overview.jpg) | `renders/roman-rows-overview.jpg` | Framed midgame render for the project front page. |
| [Document divider](../renders/roman-rows-divider.png) | `renders/roman-rows-divider.png` | Ornament shared by the Markdown guides. |
| [Example turn](../renders/example-turn.gif) | `renders/example-turn.gif` | Looping Blender render of a blue Large covering a red Medium and taking control of the center. |
| [Nested openings](../renders/nested-openings.png) | `renders/nested-openings.png` | Top-down view showing the rims of all three pieces in one stack. |
| [Oculus detail](../renders/oculus-detail.png) | `renders/oculus-detail.png` | Close-up of the spherical dome and straight cylindrical opening. |

## Build scripts

| File | Repository path | Description |
|---|---|---|
| [Open-top builder](../scripts/build_open_top.py) | `scripts/build_open_top.py` | Rebuilds the complete Blender project from the studio template and exports seven STLs. |
| [Stone rail builder](../scripts/build_stone_board.py) | `scripts/build_stone_board.py` | Models the staggered stone blocks, flat bases, and complementary peaked joints, then exports the board plate. |
| [Base geometry builder](../scripts/build_set.py) | `scripts/build_set.py` | Creates the base studio scene and provides shared geometry and STL export functions. |
| [Studio setup](../scripts/studio_render.py) | `scripts/studio_render.py` | Configures the product materials, lighting, and white studio backdrop. |
| [Product cameras](../scripts/product_cameras.py) | `scripts/product_cameras.py` | Sets up and renders the detail, three-quarter, and high overview cameras. |
| [Example-turn renderer](../scripts/render_example_turn.py) | `scripts/render_example_turn.py` | Creates the Blender keyframes and renders the example turn and exploded rail diagram. |
| [Visual guide builder](../scripts/build_visual_guides.py) | `scripts/build_visual_guides.py` | Builds the example-turn GIF, one-page PDF, and Markdown artwork. |
| [Bambu project builder](../scripts/build_bambu_project.py) | `scripts/build_bambu_project.py` | Recreates the three P1S plates from STLs, slices the saved project, and records the build inputs and printer profile. |
| [Print packager](../scripts/package_prints.py) | `scripts/package_prints.py` | Builds print ZIPs. For a versioned release, it checks the build receipt and writes the ZIP checksum and release manifest. |

## Git configuration

| File | Repository path | Description |
|---|---|---|
| [Git attributes](../.gitattributes) | `.gitattributes` | Marks Blender and media files as binary and sets line endings for text files. |
| [Git ignore rules](../.gitignore) | `.gitignore` | Excludes local exports, legacy iterations, Blender backups, and machine-generated cache files. |

## Local print exports

Generated files live in `dist/`. Published downloads go on [GitHub Releases](https://github.com/cbankoff/pantheon/releases). See the [build and release guide](build-and-release.md) for the packaging steps.

| Local path | Description |
|---|---|
| `dist/rebuild/Roman Rows - P1S.3mf` | Editable Bambu Studio project with red and blue player plates and a dark gray stone board plate. |
| `dist/rebuild/STL/piece_small.stl` | Single Small piece for a test print or replacement. |
| `dist/rebuild/STL/piece_medium.stl` | Single Medium piece for a test print or replacement. |
| `dist/rebuild/STL/piece_large.stl` | Single Large piece for a test print or replacement. |
| `dist/rebuild/STL/plate_one_player_9_pieces.stl` | Layout of nine pieces for one player color. |
| `dist/rebuild/STL/stone_board_lower_slots_up.stl` | Single 240 mm lower rail with upward-facing peaked joints. |
| `dist/rebuild/STL/stone_board_upper_slots_down.stl` | Single 240 mm upper rail with downward-facing peaked notches. |
| `dist/rebuild/STL/plate_2_lower_2_upper_stone_rails.stl` | Two upper and two lower rails on one 240 × 74 mm plate. |
| `dist/roman-rows-print-files.zip` | P1S project, seven STLs, illustrated PDF, and print notes. |
| `dist/roman-rows-stls.zip` | Raw STL download with the illustrated PDF and print notes. |
| `dist/rebuild/bambu-build.json` | Verification receipt for the rebuilt P1S project, its input STLs, and its source commit. |
| `dist/roman-rows-vMAJOR.MINOR.PATCH.zip` | Versioned release bundle built from the verified rebuild. |
| `dist/roman-rows-vMAJOR.MINOR.PATCH.zip.sha256` | SHA-256 checksum of the versioned ZIP. |
| `dist/roman-rows-vMAJOR.MINOR.PATCH-manifest.json` | Release provenance with source commit, printer profile, and checksums. |
