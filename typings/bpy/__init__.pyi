"""Small project-local stubs for Blender's embedded Python API."""

from collections.abc import Iterator
from . import types as types
from .types import (
    Image,
    Material,
    Mesh,
    Light,
    Camera,
    Object,
    Collection,
    Scene,
    Screen,
)

class _Images:
    def load(self, filepath: str, *, check_existing: bool) -> Image: ...

class _Materials:
    def new(self, name: str) -> Material: ...

class _Meshes:
    def new(self, name: str) -> Mesh: ...

class _Lights:
    def new(self, name: str, type: str) -> Light: ...

class _Cameras:
    def new(self, name: str) -> Camera: ...

class _Objects:
    def new(self, name: str, object_data: Mesh | Light | Camera) -> Object: ...
    def __iter__(self) -> Iterator[Object]: ...

class _Collections:
    def new(self, name: str) -> Collection: ...

class _Data:
    images: _Images
    materials: _Materials
    meshes: _Meshes
    lights: _Lights
    cameras: _Cameras
    objects: _Objects
    collections: _Collections
    screens: list[Screen]

class _Filepaths:
    file_preview_type: str
    save_version: int

class _Preferences:
    filepaths: _Filepaths

class _Context:
    scene: Scene
    preferences: _Preferences
    object: Object | None

class _ObjectOps:
    def select_all(self, *, action: str) -> set[str]: ...
    def delete(self, *, use_global: bool) -> set[str]: ...

class _MeshOps:
    def primitive_plane_add(
        self, *, size: float, location: tuple[float, float, float]
    ) -> set[str]: ...

class _WindowOps:
    def save_as_mainfile(self, *, filepath: str) -> set[str]: ...
    def open_mainfile(self, *, filepath: str) -> set[str]: ...

class _RenderOps:
    def render(self, *, write_still: bool) -> set[str]: ...

class _Ops:
    object: _ObjectOps
    mesh: _MeshOps
    wm: _WindowOps
    render: _RenderOps

class _Path:
    def abspath(self, filepath: str) -> str: ...

class _App:
    version_string: str

data: _Data
context: _Context
ops: _Ops
path: _Path
app: _App
