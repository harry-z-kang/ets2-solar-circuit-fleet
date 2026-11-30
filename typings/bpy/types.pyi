"""The Blender RNA surface consumed by Solar Circuit, without dynamic fallbacks."""

from collections.abc import Iterable, Iterator, Sequence
from typing import Literal, overload
from mathutils import Vector, Euler, Matrix

class Image:
    filepath: str

class NodeLink:
    from_socket: NodeSocket

class NodeSocket:
    default_value: float | tuple[float, ...]
    links: Sequence[NodeLink]

class _Sockets:
    def __getitem__(self, key: str | int) -> NodeSocket: ...
    def __contains__(self, key: str) -> bool: ...

class Node:
    type: str
    inputs: _Sockets
    outputs: _Sockets

class ShaderNodeTexImage(Node):
    image: Image | None
    interpolation: str

class ShaderNodeUVMap(Node):
    uv_map: str

class _Nodes:
    def __iter__(self) -> Iterator[Node]: ...
    def __getitem__(self, key: str) -> Node: ...
    @overload
    def new(self, type: Literal["ShaderNodeTexImage"]) -> ShaderNodeTexImage: ...
    @overload
    def new(self, type: Literal["ShaderNodeUVMap"]) -> ShaderNodeUVMap: ...
    @overload
    def new(self, type: str) -> Node: ...

class _Links:
    def new(self, input: NodeSocket, output: NodeSocket) -> NodeLink: ...

class NodeTree:
    nodes: _Nodes
    links: _Links

class Material:
    use_nodes: bool
    use_backface_culling: bool
    node_tree: NodeTree | None
    surface_render_method: str
    diffuse_color: tuple[float, float, float, float]

class MeshLoop:
    vertex_index: int

class MeshPolygon:
    use_smooth: bool

class _UVData:
    def foreach_set(self, attribute: str, values: Iterable[float]) -> None: ...

class MeshUVLoopLayer:
    data: _UVData

class _UVLayers:
    def new(self, *, name: str) -> MeshUVLoopLayer: ...
    def __contains__(self, name: str) -> bool: ...

class _MaterialSlots:
    def __iter__(self) -> Iterator[Material | None]: ...
    def append(self, material: Material) -> None: ...

class Mesh:
    name: str
    loops: Sequence[MeshLoop]
    polygons: Sequence[MeshPolygon]
    uv_layers: _UVLayers
    materials: _MaterialSlots
    def from_pydata(
        self,
        vertices: Iterable[Iterable[float]],
        edges: Iterable[tuple[int, int]],
        faces: Iterable[tuple[int, int, int]],
    ) -> None: ...
    def update(self) -> None: ...
    def normals_split_custom_set_from_vertices(
        self, normals: Iterable[Iterable[float]]
    ) -> None: ...

class Light:
    energy: float
    shape: str
    size: float

class Camera:
    type: str
    ortho_scale: float
    clip_start: float
    clip_end: float

class Object:
    name: str
    type: str
    data: Mesh | Light | Camera | None
    location: Vector
    rotation_euler: Euler
    matrix_world: Matrix
    bound_box: Sequence[Sequence[float]]
    def __setitem__(self, key: str, value: str | int) -> None: ...

class _Objects:
    def link(self, obj: Object) -> None: ...
    def __iter__(self) -> Iterator[Object]: ...

class _Collections:
    def link(self, collection: Collection) -> None: ...

class Collection:
    objects: _Objects
    children: _Collections

class _ImageSettings:
    file_format: str

class _RenderSettings:
    engine: str
    resolution_x: int
    resolution_y: int
    resolution_percentage: int
    image_settings: _ImageSettings
    filepath: str

class _CyclesSettings:
    device: str
    samples: int
    use_denoising: bool

class _ViewSettings:
    view_transform: str
    look: str

class World:
    use_nodes: bool
    node_tree: NodeTree | None

class Scene:
    collection: Collection
    objects: Sequence[Object]
    render: _RenderSettings
    cycles: _CyclesSettings
    view_settings: _ViewSettings
    world: World | None
    camera: Object | None
    def __setitem__(self, key: str, value: str) -> None: ...

class _Region3D:
    view_perspective: str

class _Shading:
    type: str

class Space: ...

class SpaceView3D(Space):
    region_3d: _Region3D | None
    shading: _Shading

class _Spaces:
    active: Space | None

class Area:
    type: str
    spaces: _Spaces

class Screen:
    areas: Sequence[Area]
