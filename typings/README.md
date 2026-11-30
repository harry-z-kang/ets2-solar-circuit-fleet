# API stub scope

These are project-local `.pyi` contracts for the external API surface actually consumed by the tools. They are included in strict Pyright checks and Black formatting. They do not implement or replace any runtime library.

- `bpy` and `mathutils` describe Blender's embedded API: mesh assembly, materials/nodes, camera/vector math, rendering and saved-scene inspection. Ordinary Python does not provide these modules. The three embedded imports suppress only `reportMissingModuleSource`; their symbols and use sites remain fully type-checked against these stubs.
- `pymupdf` describes the SVG document/page/pixmap rendering calls used by `svg.py`, where the installed package has no suitable type declarations.

The stubs use concrete attributes, collection element types and return values. There are no `Any` annotations or catch-all attribute fallbacks. Keep them limited to APIs used by the project; add a precise declaration when new code needs another API. Native Blender render and saved-scene checks verify the runtime side of these contracts.
