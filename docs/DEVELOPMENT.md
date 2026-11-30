# Editing and validating liveries

The approved release stays **0.5.4**. Routine source edits do not create tags, bump versions or publish releases. The three `mods/` files are approved installation archives; builds write copies under ignored `rebuilt/mods/`.

## Setup

From this checkout in PowerShell:

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -e ".[dev]"
.venv/Scripts/solar-circuit.exe --help
```

Use **Python 3.15 or newer** to create the environment. The package declares Pillow 13.0.0 and PyMuPDF 1.28.2. The `dev` extra installs Black, Pyright and NumPy, which supplies the optional array types referenced by Pillow's annotations. `python -m solar_circuit` is equivalent to the console command. The tools are repository-scoped; keep the editable installation or set `SOLAR_CIRCUIT_ROOT`. Fleet caption authoring also uses Windows Arial.

## Inputs and outputs

| Location | Role |
| --- | --- |
| `textures/*.svg` | 110 canonical active maps. Some use vector elements; geometry-calibrated maps embed authored raster artwork. |
| `artwork/` | Team logo, supplied SR4 illustration and four current pre-logo panel bases |
| `config/textures.json` | Active map inventory, dimensions, mip levels and recorded template names |
| `config/release.json` | Approved version, module names and immutable module hashes |
| `config/liveries/` | Physical stripe/logo calibration and accessory routing |
| `config/blender/` | Inspection assemblies and part/texture selections |
| `config/baselines/` | Hashes protecting unrelated liveries and approved release payloads |
| `source/solar_circuit/` | Shared library and command implementations |
| `typings/` | Narrow API stubs for the consumed Blender/mathutils and PyMuPDF interfaces |
| `reports/*.json` | Regenerated validation results; ignored by Git |
| `rebuilt/` | Regenerated PNG/DDS exports and module copies; ignored by Git |
| `work/` | Private models, scenes, extracted definitions and local caches; ignored by Git |

The retained SVGs reproduced all 110 published active DDS maps byte for byte during cleanup. Some published archives still contain unused legacy maps; builds preserve their members so unselected payloads and the approved archives remain intact.

## Edit and build

Edit an SVG and export it, or rebuild the complete active inventory:

```powershell
.venv/Scripts/solar-circuit.exe build --texture volvo-9700-dd
.venv/Scripts/solar-circuit.exe build
```

Use `--exports-only` to skip module copies. Copies retain approved filenames/version and unrelated archive members. Nothing is installed automatically. Enable either the approved module or its rebuilt copy, one per module.

Current generators replace canonical SVGs from their layout/base inputs. Export direct SVG edits with `build` instead of regenerating them:

```powershell
.venv/Scripts/solar-circuit.exe fh6 --package
.venv/Scripts/solar-circuit.exe coaches --package
.venv/Scripts/solar-circuit.exe fleet --select trk_iveco_sway_cabin_a --package
```

`fh6 --calibrate`, `coaches --calibrate` and `fleet --calibrate` derive placement from private model geometry. `fleet --accessories` recalibrates accessory colors and routing using local model/definition inputs. Defaults are `work/panel-refinement/converted` and `work/fleet-qa/game`; override with `--models` and `--game-defs`. Calibration intentionally changes authoring inputs and needs visual review. Normal builds need neither Blender nor the game.

## Validate

```powershell
.venv/Scripts/black.exe --check .
.venv/Scripts/pyright.exe
.venv/Scripts/python.exe -m unittest discover -s tests -v
.venv/Scripts/solar-circuit.exe validate-release
.venv/Scripts/solar-circuit.exe validate-fleet --exports rebuilt/textures
.venv/Scripts/solar-circuit.exe audit --exports rebuilt/textures
```

`pyproject.toml` sets Pyright to **strict** mode for the package, tests and stubs, and targets Python 3.15 in both Pyright and Black. All functions have annotated parameters and return values. Shared `TypedDict` schemas cover configuration, parsed geometry, materials and inspection data. No project annotations use `Any`. JSON decoding has one explicit type-assertion boundary in `jsonio.py`; it does not replace runtime validation. The Blender API stubs let the embedded scripts receive the same strict checks without importing Blender on the host. See [stub scope](../typings/README.md).

Exact export comparisons apply to the approved sources; intentional livery edits will differ until reviewed. `validate-fleet --renders work/fleet-qa/after` checks saved four-view evidence against current module hashes. Reports are regenerated under ignored `reports/`.

After intentional public file changes, refresh the manifest with `solar-circuit audit --write-checksums`. `SHA256SUMS.json` covers existing tracked and unignored public files, excluding itself. The audit checks canonical maps, module hashes, documentation links and accidental model redistribution. It never downloads, tags or publishes.
