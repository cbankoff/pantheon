# Build and release Roman Rows

## Regenerate the model

Run with Blender 5.2 from the repository root. On macOS, use `/Applications/Blender.app/Contents/MacOS/Blender` in place of `blender` if needed.

```sh
blender --background models/studio-template.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/build_open_top.py
```

This writes an editable Blender file and six STLs under **dist/rebuild/**. Add `-- --inspection` to render the nesting and oculus inspection views as well. After verifying a new build, copy its STLs into **dist/STL** to prepare an updated release package.

## Rebuild the player guides

Render the example turn and rail illustration with Blender, then assemble the looping GIF and PDF with Python using Pillow and ReportLab.

```sh
blender --background models/roman-rows.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/render_example_turn.py
python3 scripts/build_visual_guides.py
```

The Blender frames are written to **dist/example-turn-frames/**. The finished files are **renders/example-turn.gif** and **docs/roman-rows-print-guide.pdf**.

## Version a release

Use a tag in the form **vMAJOR.MINOR.PATCH**. Start at **v0.1.0**. Bump the patch for corrections and print-profile refinements, the minor version for compatible additions, and the major version for changes that break compatibility with previously printed parts or change the core rules.

Start from a clean commit on **main**. Verify that every plate slices and that the STLs match the model at that commit.

## Build the ZIP

Place the six verified STLs in **dist/STL** and **Roman Rows - P1S.3mf** in **dist/roman-rows-print-files/**. Run these commands from the repository root, changing the tag for each release.

```sh
tag=v0.1.0
python3 scripts/package_prints.py --include-bambu
cp dist/roman-rows-print-files.zip "dist/roman-rows-${tag}.zip"
unzip -t "dist/roman-rows-${tag}.zip"
```

The ZIP opens to one P1S project at the root, beside **STL/** and the print notes. The project has separate red, blue, and black plates. Run the packager without `--include-bambu` for a separate STL-only download.

## Send the ZIP to GitHub Releases

Create and push the annotated tag from the same commit used to build the ZIP. The ZIP is a release attachment.

```sh
git tag -a "$tag" -m "Roman Rows $tag"
git push origin "$tag"
gh release create "$tag" "dist/roman-rows-${tag}.zip"   --repo cbankoff/pantheon --verify-tag --draft   --title "Roman Rows $tag" --generate-notes
```

Review the draft on [GitHub Releases](https://github.com/cbankoff/pantheon/releases), summarize the changes, and publish it when the ZIP is ready for download. The GitHub CLI account needs write access to the repository to upload a release asset. You can also create the draft and attach the ZIP through GitHub’s web interface using the same pushed tag. [GitHub release documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

## Project layout

See the [file index](file-index.md) for the complete list of project files.

- [models/roman-rows.blend](../models/roman-rows.blend) is the approved model. Open **Assembled Preview**, **Print Plates**, or **Nesting Inspection** from Blender’s scene dropdown.
- [models/studio-template.blend](../models/studio-template.blend) is the source scene for the geometry builder and contains the studio, materials, cameras, and assembly layout.
- [scripts/](../scripts/) contains the Blender geometry, studio, and camera scripts plus the print packager.
- [renders/](../renders/) contains the [midgame view](../renders/midgame.png), [oculus detail](../renders/oculus-detail.png), and [top-down nesting view](../renders/nested-openings.png).
- **dist/** holds generated files and release ZIPs. **archive/** holds earlier local iterations. Both folders are ignored by Git.
