# Repository cleanup audit

Audited the complete public checkout and ignored local build/render folders on 2026-11-30. The approved release remains **0.5.4**. No tag, release, gameplay definition or livery artwork changed.

## Public files

Removed **526 obsolete or duplicated files**, totaling **1,950,352,558 bytes** (about 1.95 GB). The public tree shrank from 666 files / 1.99 GB to approximately 184 files / 38 MB. Git history is retained, so this reduces the working tree and future checkout contents; it does not rewrite or shrink old Git history.

| Folder | Removed files | Decision |
| --- | ---: | --- |
| `textures/` | 289 | Removed all 266 derived PNG/DDS exports and 23 unreferenced SVG maps; kept the 110 runtime-referenced canonical SVGs. Exports regenerate under ignored `rebuilt/textures/`. |
| `artwork/` | 101 | Removed duplicate fleet PNG bases, redundant accessory bases, unused concept masters/decals and the superseded SR4 sketch. Kept the team logo, supplied SR4 illustration and four active pre-logo panel bases. |
| `previews/` | 27 | Removed superseded schematic, atlas and iteration previews; kept 12 current inspection images. |
| `source/` | 96 | Replaced flat historical recipes and report snapshots with the `solar_circuit` package. Eleven active JSON inputs/baselines moved to `config/`; generated reports are ignored. |
| `docs/` | 12 | Replaced historical stage guides with current coverage, development, Blender and audit documentation. |
| Root | 1 | Removed the duplicate README.txt and refreshed README.md and the offline guide. |

Unused runtime map sets removed from the loose source tree:

- `h8_scania_r_2016_skirts`
- `h8_scania_s_2016_skirts`
- `md_daf_2021_main_mirrors_camera`
- `md_daf_2021_main_mirrors_standard`
- `md_daf_2021_sideskirts_4x`
- `md_daf_2021_sun_visor`
- `md_daf_xd_mirrors`
- `md_daf_xd_mirrors_camera`
- `md_daf_xd_sideskirts`
- `md_daf_xd_sun_visor`
- `md_daf_xf_electric_mirrors`
- `md_daf_xf_electric_sideskirts`
- `scania-s-sideskirts-4x`
- `scania-s-sideskirts-6x-long`
- `scania-s-sideskirts-6x-short`
- `solid-gold`
- `trk_iveco_sway_sideskirts`
- `trk_man_tgx_euro6_sideskirts_4x`
- `trk_man_tgx_euro6_sideskirts_6x2_long`
- `trk_man_tgx_euro6_sideskirts_6x2_short`
- `trk_man_tgx_euro6_sideskirts_6x4`
- `trk_man_tgx_euro6_sideskirts_8x`
- `trk_renault_etech_t_sideskirts`

The approved `.scs` archives retain their unused legacy members. Rewriting those release archives would change their hashes, so the new builder preserves every unselected member. Both attribution and Paint Job Packer license files remain; archival provenance links point to the immutable [v0.5.4 source snapshot](https://github.com/harry-z-kang/ets2-solar-circuit-fleet/tree/v0.5.4/source).

## Ignored local folders

Removed **16,101 superseded local files**, totaling **30,163,438,740 bytes** (about 28.1 GiB), before incidental temporary-cache cleanup. This includes earlier truck/FH6/coach render iterations, copied old mod seeds, previous release bundles, obsolete conversion probes and unused extracted paint caches. All deletion targets were resolved inside this workspace before removal.

Retained the ConverterPIX executable and converted model/material tree, current extracted fleet definitions, reusable private template references, the final 304 truck renders/scenes, final focus-vehicle inspection evidence and the published v0.5.4 bundle. No files outside this checkout or active ETS2 installation/profile files were changed.

The 76 saved fleet scenes previously referenced loose DDS exports. Their external image paths and reports now point to hash-identical exports under `rebuilt/textures/`. Scene files were reopened and saved with those paths. Fresh Blender runs now extract only textures needed by selected assemblies, avoiding a full-fleet cache for each small check.

## Verification

- All **110 active SVGs** reproduced their packaged DDS data byte for byte before derived copies were removed.
- All **110 canonical SVG files** retain their pre-cleanup hashes; current coach and FH6 generators reproduce their approved images exactly.
- The package installed successfully in editable mode; all command help paths run outside Blender. Six regression tests cover BC3 mip chains/opacity, archive preservation, routing, input errors and selective texture caching.
- All **2,812 fleet checks** and **450 approved-release payload checks** pass, including hashes for the retained 304 rendered views.
- All **845 saved fleet-scene checks** pass after DDS path relocation. Fresh FH6/Scania renders, saved-scene checks and gallery generation also pass through the new package.
- Full rebuild copies retain all **445 archive members** with byte-identical payloads. The three approved module files retain their complete original SHA-256 hashes.
- Repository audit checks active texture dependencies, DDS dimensions/mips, current configuration references, local documentation links, public checksums and private-model exclusion. Reports regenerate under ignored `reports/`.

## Keeping the tree clean

Canonical sources belong in `textures/`, reusable art in `artwork/`, current inputs in `config/` and shared code in `source/solar_circuit/`. PNG/DDS exports and local module copies belong in `rebuilt/`; generated report JSON belongs in `reports/`; private models and inspection output belong in `work/`. These generated paths are ignored. Historical recipes and experiments can be recovered from Git history instead of remaining in the active tree.

See [development](DEVELOPMENT.md), [Blender inspection](BLENDER-VISUAL-CHECK.md) and [current coverage](FLEET.md).
