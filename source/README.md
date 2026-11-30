# Solar Circuit tools

`solar_circuit` is the shared Python package. With Python 3.15 or newer, from the repository root:

```powershell
.venv/Scripts/python.exe -m pip install -e ".[dev]"
.venv/Scripts/solar-circuit.exe --help
```

`python -m solar_circuit` provides the same commands. Use an editable installation so the tools and repository assets stay together. `SOLAR_CIRCUIT_ROOT` selects another checkout when needed.

| Module | Purpose |
| --- | --- |
| `build`, `svg`, `dds`, `archives`, `paint` | Shared rendering, opaque BC3 mip chains, archive updates and accessory definitions |
| `liveries` | Current fleet calibration, FH6 Van Leer composition and coach mark placement |
| `geometry` | Read-only ConverterPIX PIM/PIT parsing and attachment transforms |
| `blender` | Private model preparation, scene assembly, rendering, galleries and saved-scene checks |
| `validation` | Fleet routing/preservation, release payloads and repository audit |
| `cli`, `paths` | Lazy command dispatch and repository locations |
| `models`, `jsonio` | Concrete data schemas and the JSON decoding boundary |

JSON inputs live in [config](../config/), canonical maps in [textures](../textures/), reusable art in [artwork](../artwork/). Generated reports go to ignored `reports/*.json`. Normal commands do not import `bpy`; Blender-specific scripts run in Blender subprocesses.

Run `.venv/Scripts/pyright.exe` for strict type checking and `.venv/Scripts/black.exe --check .` for formatting. Both tools target Python 3.15 through `pyproject.toml`; the checks cover package code, tests and the [API stubs](../typings/README.md).

See [development](../docs/DEVELOPMENT.md) and [Blender inspection](../docs/BLENDER-VISUAL-CHECK.md). Retired flat scripts remain in the [v0.5.4 source snapshot](https://github.com/harry-z-kang/ets2-solar-circuit-fleet/tree/v0.5.4/source).
