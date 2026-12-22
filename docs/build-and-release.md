# Build and release Roman Rows

![](../renders/roman-rows-divider.png)

## Regenerate the model

Run with Blender 5.2 from the repository root. On macOS, use `/Applications/Blender.app/Contents/MacOS/Blender` in place of `blender` if needed.

```sh
blender --background models/studio-template.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/build_open_top.py
```

This writes **dist/rebuild/roman-rows.blend** and seven files in **dist/rebuild/STL/**. The build creates the nesting pieces and the two complementary 240 mm stone rails directly from the repository. Pass `-- --renders --inspection` to render all three product angles, the stone rail detail, and both nesting inspection views.

## Build the three-plate Bambu project

Install Bambu Studio and use its bundled printer, process, and filament profiles. The build was tested with Bambu Studio **02.09.02.65** on macOS.

```sh
python3 scripts/build_bambu_project.py
```

The script reads the fresh STLs in **dist/rebuild/STL/**, recreates the red and blue player plates and the dark gray stone board plate, and saves **dist/rebuild/Roman Rows - P1S.3mf**. It reopens and slices the saved project to check the filament assignments, layer heights, and support setting. The build receipt **dist/rebuild/bambu-build.json** records the Git commit, exact input hashes, saved project hash, and printer profile.

If Bambu Studio is installed elsewhere, specify its CLI executable with `--bambu-studio` and its bundled **profiles/BBL/** directory with `--profiles`. [Bambu Studio CLI documentation](https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage)

## Rebuild the player guides

Render the example turn and rail illustration with Blender, then build the looping GIF, PDF, and Markdown artwork with Python using Pillow and ReportLab.

```sh
blender --background models/studio-template.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/build_open_top.py -- --renders --inspection
cp dist/rebuild/roman-rows.blend models/roman-rows.blend
cp dist/rebuild/midgame.png dist/rebuild/kid-pov.png dist/rebuild/high-overview.png \
  dist/rebuild/stone-board-detail.png dist/rebuild/nested-openings.png \
  dist/rebuild/oculus-detail.png renders/
blender --background dist/rebuild/roman-rows.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/render_example_turn.py
python3 scripts/build_visual_guides.py
```

The Blender frames are written to **dist/example-turn-frames/**. The visual guide script writes **docs/roman-rows-print-guide.pdf**, **renders/example-turn.gif**, **renders/roman-rows-overview.jpg**, and **renders/roman-rows-divider.png**.

## Version a release

Use a tag in the form **vMAJOR.MINOR.PATCH**. During beta, use **v0.MINOR.0** for new feature releases, including changes that affect fit with previously printed parts. Use the patch number for corrections and print-profile refinements. Mark each beta as a prerelease on GitHub.

Start from a clean commit on **main**. Verify that every plate slices and that the STLs match the model at that commit.

## Build the versioned ZIP

After running both builders at the release commit, set the tag name and package the verified output.

```sh
tag=v0.2.0
python3 scripts/package_prints.py --include-bambu --version "$tag"
unzip -t "dist/roman-rows-${tag}.zip"
(cd dist && shasum -a 256 -c "roman-rows-${tag}.zip.sha256")
```

The packager checks that the current source commit, all seven STL hashes, and the P1S file hash match the build receipt. It writes three release files:

| File | Purpose |
|---|---|
| `roman-rows-v0.2.0.zip` | Editable P1S project at the ZIP root, with the raw files in **STL/** and the print notes and PDF guide alongside them. |
| `roman-rows-v0.2.0.zip.sha256` | SHA-256 checksum for verifying the downloaded ZIP. |
| `roman-rows-v0.2.0-manifest.json` | Source commit, Bambu Studio version, saved P1S profile and per-plate settings, and SHA-256 checksums for the ZIP and its geometry. |

Use the manifest's commit and Bambu Studio version to recreate the same setup. Bambu Studio can assign new IDs and timestamps when it saves a project. The ZIP checksum verifies the bytes of that particular release.

For a local bundle from **dist/rebuild/**, run the packager without `--version`. Add `--include-bambu` to include the freshly built P1S project.

## Send the ZIP to GitHub Releases

Tag the source commit recorded in the manifest. Upload the ZIP, checksum, and manifest together.

```sh
commit=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["source_commit"])' \
  "dist/roman-rows-${tag}-manifest.json")
git tag -a "$tag" "$commit" -m "Roman Rows $tag"
git push origin "refs/tags/$tag"

gh release create "$tag" \
  "dist/roman-rows-${tag}.zip" \
  "dist/roman-rows-${tag}.zip.sha256" \
  "dist/roman-rows-${tag}-manifest.json" \
  --repo cbankoff/pantheon --verify-tag --draft --prerelease \
  --title "Roman Rows $tag" --generate-notes
```

Review the draft on [GitHub Releases](https://github.com/cbankoff/pantheon/releases), confirm the three attachments, and publish when ready. The GitHub CLI account needs write access to upload release files. You can also create the draft and attach the same files through the GitHub web interface using the pushed tag. [GitHub release documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

## Project layout

See the [file index](file-index.md) for the complete list of project files.

- [models/roman-rows.blend](../models/roman-rows.blend) is the production model. Open **Assembled Preview**, **Print Plates**, **Stone Rail Detail**, or **Nesting Inspection** from Blender’s scene dropdown.
- [models/studio-template.blend](../models/studio-template.blend) is the source scene for the geometry builder and contains the studio, materials, cameras, and assembly layout.
- [scripts/](../scripts/) contains the Blender geometry, studio, and camera scripts plus the print packager.
- [renders/](../renders/) contains the [midgame view](../renders/midgame.png), [kid’s-eye view](../renders/kid-pov.png), [high overview](../renders/high-overview.png), [stone rail detail](../renders/stone-board-detail.png), [oculus detail](../renders/oculus-detail.png), and [top-down nesting view](../renders/nested-openings.png).
- **dist/** holds generated files and release ZIPs. **archive/** holds earlier local iterations. Both folders are ignored by Git.
