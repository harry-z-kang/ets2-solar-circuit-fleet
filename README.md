# Solar Circuit — ETS2 Fleet

A personal Georgia Tech Solar Racing alumni fleet: white upper panels, navy lower panels, gold stripes and proportional team marks. Current approved release: **v0.5.4**.

![Representative truck inspection views](previews/truck-fleet-preview.jpg)

| Module | Coverage |
| --- | --- |
| [Trucks](mods/gtsr-trucks-v0.5.4.scs) | 77 paint definitions across 25 SCS truck families, including supported stock 8×4 configurations |
| [Coaches](mods/gtsr-coaches-v0.5.4.scs) | MAN Lion's Coach 13.9/12.1 m, Scania Touring 13.7/12.9 m and Volvo 9700 DD |
| [Trailers](mods/gtsr-trailers-v0.5.4.scs) | SCS owned box trailers: curtainsider and dry-freighter Long, Double and B-Double maps |

Copy the desired `.scs` files into your ETS2 user-data `mod` folder and enable them in Mod Manager. Enable one copy of each module, replacing older versions. The usual Windows location is `Documents/Euro Truck Simulator 2/mod`; OneDrive or a custom game home directory can change it. Matching vehicle/coach DLC is required.

On the FH6 Aero Globetrotter XL choose **Solar Circuit - Van Leer**, with **TK-05 / VAN LEER** on the cab. Other supported vehicles retain Alumni Support or Heavy Support 8x4 paint options. Use native **painted** accessory selections to continue the navy/gold band; plastic/chrome parts keep their materials. Paint jobs cost EUR 1,000 and unlock at level 0, subject to the vehicle's own requirements.

All 77 truck paint definitions have Blender inspection coverage, including the separately refined FH6. The three focus coaches were also checked. Blender approximates native materials; confirm final appearance in ETS2. [Coverage and current design details](docs/FLEET.md). [Offline visual guide](FLEET-GUIDE.html).

## Source and workflow

The [Python package](source/README.md) provides one `solar-circuit` command for building, authoring, Blender inspection and validation. The [development guide](docs/DEVELOPMENT.md) explains input/output folders; the [Blender guide](docs/BLENDER-VISUAL-CHECK.md) gives repeatable visual checks.

Canonical active SVG maps live in `textures/`, reusable marks and panel bases in `artwork/`, and current JSON inputs in `config/`. Generated exports, module copies, reports and private game/model data are ignored. Builds write under `rebuilt/` and preserve the approved installable archives.

The [cleanup audit](docs/CLEANUP-AUDIT.md) records removed duplicates and retired files. Older recipes, reports and previews remain available in [Git history at v0.5.4](https://github.com/harry-z-kang/ets2-solar-circuit-fleet/tree/v0.5.4). Tags and releases change only on explicit request.

Team artwork and marks retain their owners' rights. See [attribution](credits/ATTRIBUTION.txt), the [Paint Job Packer license](credits/Paint-Job-Packer-MIT.txt) and [checksums](SHA256SUMS.json). This is a personal tribute, not an official team product.
