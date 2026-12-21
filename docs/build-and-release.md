# Build and release Roman Rows

## Regenerate the model

Run with Blender 5.2 from the repository root. On macOS, use `/Applications/Blender.app/Contents/MacOS/Blender` in place of `blender` if needed.

```sh
blender --background models/studio-template.blend --disable-autoexec \
  --python-exit-code 1 --python scripts/build_open_top.py
```

This writes an editable Blender file and six STLs under **dist/rebuild/**. Add `-- --inspection` to render the nesting and oculus inspection views as well. After verifying a new build, copy its STLs into **dist/STL** to prepare an updated release package.

## Package a release

Place the six verified STLs in **dist/STL** and the two verified Bambu Studio projects in **dist/Bambu Studio**. Create the combined release bundle with:

```sh
python3 scripts/package_prints.py --include-bambu
```

Attach **dist/roman-rows-print-files.zip** to the GitHub release. It contains the two Bambu Studio projects, two STL plates, four individual STLs, and the print notes. Run the same command without `--include-bambu` to create **dist/roman-rows-stls.zip** with the raw STL files and print notes. [GitHub’s guidance on distributing large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github#distributing-large-binaries)

## Project layout

- [models/roman-rows.blend](../models/roman-rows.blend) is the approved model. Open **Assembled Preview**, **Print Plates**, or **Nesting Inspection** from Blender’s scene dropdown.
- [models/studio-template.blend](../models/studio-template.blend) is the source scene for the geometry builder and contains the studio, materials, cameras, and assembly layout.
- [scripts/](../scripts/) contains the Blender geometry, studio, and camera scripts plus the print packager.
- [renders/](../renders/) contains the [midgame view](../renders/midgame.png), [oculus detail](../renders/oculus-detail.png), and [top-down nesting view](../renders/nested-openings.png).
- **dist/** holds generated files and release ZIPs. **archive/** holds earlier local iterations. Both folders are ignored by Git.
