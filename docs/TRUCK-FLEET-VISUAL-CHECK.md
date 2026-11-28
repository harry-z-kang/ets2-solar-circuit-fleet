# Truck fleet Blender visual check

The remaining **76 paint definitions across 25 truck families** have been inspected from both sides and both front corners in Blender 5.3.0. This includes standard cabins and supported heavy chassis. The existing FH6 Aero XL Van Leer artwork is preserved.

![Representative Blender truck inspection views](../previews/truck-fleet-preview.jpg)

## Adjustments

- Replaced approximate rectangular body bands with paint calibrated to the local model geometry. Gold stripes share a physical height across painted body panels and supported separate accessories.
- Resized and placed side logos within usable paint areas on each cabin. The older Iveco and Renault bands were raised below the windows; the Premium normal cab has its own smaller logo placement. Remaining Volvo logos move rearward by 10 cm for mirror clearance.
- Assigned explicit navy paint to lower painted accessories and white to painted mirrors, camera mirror housings and sunshades. Separate heavy-chassis maps align painted equipment towers with the cab stripe.
- Removed decorative solar panels that landed above the windscreen on three raised-roof variants; correctly placed roof artwork is retained.
- Included separate DAF door meshes and corrected native attachment-variant selection, nested pins, empty part lists and string material attributes in the Blender importer. Unavailable transparent decals are omitted instead of appearing as solid gray overlays.

Only the truck module changes. Paint-job identifiers, prices, unlock levels, supported cabins and chassis remain intact. The coach and trailer modules and FH6 Aero XL Van Leer payload are checked against the previous build. Release **v0.5.4** promotes this verified update with matching module filenames and metadata. Its new Git tag identifies the release packaging commit; the v0.5.3 tag is preserved.

## Install

Replace the existing truck module with [gtsr-trucks-v0.5.4.scs](../mods/gtsr-trucks-v0.5.4.scs). Enable one truck module copy. Choose native **painted** accessory options where offered; plastic and chrome retain their native materials.

These are representative inspection assemblies rather than saved game profiles. Some optional steps, handles or mirrors may be absent where an unconfigured interior supplies the attachment. Older trucks can have light lower trim that is outside the livery shader. Glazing is opaque and Blender approximates the SCS materials. Native ETS2 appearance has not been tested in this pass.

## Repeat the checks

See the [Blender workflow](BLENDER-VISUAL-CHECK.md) for private model preparation. From the repository folder:

```powershell
.venv/Scripts/python.exe source/prepare_blender_models.py --config source/blender-fleet-vehicles.json
.venv/Scripts/python.exe source/blender_qa.py --all --config source/blender-fleet-vehicles.json --output work/truck-fleet --views left,right,front-left,front-right --width 1120 --samples 8
.venv/Scripts/python.exe source/truck_fleet_report.py --output work/truck-fleet
.venv/Scripts/python.exe source/validate_truck_fleet.py --renders work/truck-fleet
```

All **2,732 export/preservation checks** and **845 saved-scene checks** passed for the 304 rendered views. Open `work/truck-fleet/index.html` for the complete four-view gallery. The renderer also saves local `.blend` scenes and inspection reports. The [export and preservation results](../source/truck-fleet-validation.json) record the inspected texture hashes and package checks. Original game meshes, extracted textures and scenes stay under ignored `work/`.

## Authored assets

[truck-fleet-calibration.json](../source/truck-fleet-calibration.json) stores stripe heights and logo placements. [truck-fleet-accessories.json](../source/truck-fleet-accessories.json) stores routing for native accessory identifiers. The color/mark bases under `artwork/fleet-bases/` contain our authored artwork rather than game textures.

`source/refine_truck_fleet.py` rebuilds the main exported assets from these bases. `--package-only` packages the existing authored DDS exports and routing into the current truck module. Optional `--calibrate` and `--accessories` passes require private model exports and an extracted native definition tree (`--models` and `--game-defs`). Existing SVG edits can also be exported using `source/rebuild.py` as described in the general workflow.
