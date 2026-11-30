# Local Blender inspection

This workflow reads privately converted installed ETS2 geometry, assigns actual DDS paint through the correct UV aliases, and assembles native visible panels, accessories and reference wheels. It uses Blender's Python API without installing an SCS addon or changing preferences. Blender 5.3.0 is installed on this machine.

Install the [Python package](DEVELOPMENT.md), then prepare private models:

```powershell
.venv/Scripts/solar-circuit.exe prepare-models
.venv/Scripts/solar-circuit.exe prepare-models --config config/blender/fleet-vehicles.json
```

This uses the existing local ConverterPIX executable at `work/panel-refinement/converter_pix.exe`. `--converter` and `--game-dir` select other locations. The converter and private exports are reusable inputs retained by cleanup. See [attribution](../credits/ATTRIBUTION.txt) for provenance.

## Four focus vehicles

```powershell
.venv/Scripts/solar-circuit.exe render --all
.venv/Scripts/solar-circuit.exe gallery --output work/blender-qa
.venv/Scripts/solar-circuit.exe check-scenes work/blender-qa
```

The default [configuration](../config/blender/vehicles.json) contains `man-lions-coach-139`, `scania-touring-137`, `volvo-9700-dd` and `fh6-van-leer`. Each gets eight views: left, right, front, rear, front-left, front-right, rear-right and roof. `--vehicle` selects one entry; `--views` takes a comma-separated subset. Use the same subset with `check-scenes --views`.

Outputs stay under ignored `work/<output>/<vehicle>/studio/`: `.blend`, PNGs and `inspection.json` with imported parts, texture hashes, warnings and camera/render paths. `gallery` creates HTML and contact sheets. Open a scene to orbit and select individual panels. `--scene-only` skips rendering, `--flat` uses unlit paint, and `--blender` selects an executable.

## Remaining truck fleet

```powershell
.venv/Scripts/solar-circuit.exe render --all --config config/blender/fleet-vehicles.json --output work/truck-fleet --views left,right,front-left,front-right --width 1120 --samples 8
.venv/Scripts/solar-circuit.exe fleet-gallery --output work/truck-fleet
.venv/Scripts/solar-circuit.exe validate-fleet --renders work/truck-fleet
.venv/Scripts/solar-circuit.exe check-scenes work/truck-fleet --views left,right,front-left,front-right
```

This configuration covers the other 76 paint definitions across 25 families, including supported heavy chassis. Final 304-view evidence remains under `work/fleet-qa/after`; validate it by substituting that output path.

## Inspect an edit

```powershell
.venv/Scripts/solar-circuit.exe build --texture volvo-9700-dd
.venv/Scripts/solar-circuit.exe render --vehicle volvo-9700-dd --texture-dir rebuilt/textures
```

An override DDS takes priority over an override PNG; unchanged maps fall back to modules named in `config/release.json`. Pass `--truck-module` and `--coach-module` to inspect other module copies. Rebuild an SVG before rendering. Blender never edits a module or game profile.

These are representative inspection assemblies. SCS materials, glazing and ride height are approximate; some optional parts attached through an unconfigured interior may be absent. Plastic/chrome parts retain their materials. Native ETS2 screenshots remain the final material/tuning check.

Original models, extracted textures, converter files, scenes and full render sets stay private under ignored `work/`. Only authored assets and selected rendered previews belong in the public repository.
