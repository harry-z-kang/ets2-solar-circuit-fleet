"""Concrete configuration, geometry and inspection data used across the tools."""

from __future__ import annotations

from collections.abc import Sequence
from typing import NotRequired, TypedDict

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Vertex = tuple[float, float, float, float, float]
PaintTriangle = tuple[list[Vertex], int]
Box = tuple[float, float, float, float]


class Part(TypedDict):
    model: str
    texture: NotRequired[str | None]
    variant: NotRequired[str]
    look: NotRequired[str]
    locator: NotRequired[str]
    locator_root: NotRequired[str]
    category: NotRequired[str]
    wheel_root: NotRequired[bool]
    accessory_id: NotRequired[str]


class BaseVehicle(TypedDict):
    main: str
    parts: list[Part]
    name: NotRequired[str]


class Vehicle(BaseVehicle):
    texture: NotRequired[str]


class FleetVehicle(BaseVehicle):
    texture: str
    paint_definition: str
    chassis_id: str
    cabin_id: str


class Locator(TypedDict):
    position: Sequence[float]
    rotation: Sequence[float]


class Material(TypedDict):
    alias: str
    effect: str
    attributes: dict[str, tuple[float, ...]]
    textures: dict[str, str]


class Piece(TypedDict):
    index: int
    material: int
    streams: dict[str, list[tuple[float, ...]]]
    aliases: dict[str, str]
    triangles: list[tuple[int, int, int]]


Model = tuple[list[Material], list[Piece]]


class Release(TypedDict):
    version: str
    previous_version: str
    source_commit: str
    modules: dict[str, str]
    module_sha256: dict[str, str]
    bundle: str


class Texture(TypedDict):
    name: str
    size: list[int]
    mip_levels: int
    format: str
    template: NotRequired[str]


class LogoPose(TypedDict):
    z_center_m: float
    width_m: float
    top_m: float
    coverage: NotRequired[float]
    fit_coverage_before_offset: NotRequired[float]


class FleetLayout(TypedDict):
    stripe_height_m: float
    caption: str
    logo: LogoPose
    logo_manual: NotRequired[LogoPose | None]
    logo_offset_m: NotRequired[list[float]]
    roof_boxes: NotRequired[list[Box]]
    omit_roof_cells: NotRequired[bool]
    stripe_width_m: NotRequired[float]
    paint_uv_alias: NotRequired[str]
    model: NotRequired[str]
    variant: NotRequired[str]


class AccessoryCalibration(TypedDict):
    model: str
    variant: str
    look: str
    stripe_height_m: float
    paint_uv_alias: str
    kind: NotRequired[str]


class FH6Layout(TypedDict):
    version: str
    truck_module: str
    coach_module: str
    texture: str
    mount: str
    logos: list[tuple[float, float, float]]
    label: str
    label_y: float
    stripe_profile: list[tuple[float, float]]
    gold_width_m: float
    placement: str


class CoachSide(TypedDict):
    side: str
    logo: tuple[float, float, float]
    fleet_y: float
    fleet_size: float
    measured_top_above_ground_m: float
    measured_center_above_ground_m: float
    measured_bottom_above_ground_m: float


class CoachLayout(TypedDict):
    fleet: str
    ground_model_y_m: float
    model: str
    sides: list[CoachSide]


class VolvoLayout(TypedDict):
    logo: tuple[float, float, float]
    car: tuple[float, float, float]
    car_asset: str
    caption: tuple[float, float, str]


class Coaches(TypedDict):
    center_above_ground_m: float
    logo_height_m: float
    coaches: dict[str, CoachLayout]
    volvo: VolvoLayout


class Check(TypedDict):
    check: str
    passed: bool


class ValidationReport(TypedDict):
    checks_passed: int
    checks_total: int
    failures: list[Check]
    checks: list[Check]


class FleetValidationReport(ValidationReport):
    version: str
    baseline_commit: str
    paint_definitions_checked: int
    families: int
    main_maps: int
    accessory_maps: int
    blender_views: int
    game_runtime_tested: bool


class ReleaseValidationReport(ValidationReport):
    version: str
    source_commit: str


class RepositoryAuditReport(ValidationReport):
    version: str
    active_textures: int
    public_files: int


class SceneValidationReport(ValidationReport):
    blender_version: str


class PaintTexture(TypedDict):
    path: str
    sha256: str


class ImportedModel(TypedDict):
    model: str
    variant: str
    look: str
    objects: int
    triangles: int
    attached: bool
    paint_texture: str | None


class Render(TypedDict):
    view: str
    path: str


class Inspection(TypedDict):
    warnings: list[str]
    models: list[ImportedModel]
    paint_textures: dict[str, PaintTexture]
    renders: list[Render]
    configuration_sha256: NotRequired[str]
    blender_version: NotRequired[str]
    vehicle: NotRequired[str]
    bounds_m: NotRequired[list[list[float]]]
    engine: NotRequired[str]
    mode: NotRequired[str]
    camera_names: NotRequired[list[str]]
    scene_path: NotRequired[str]
    game_runtime_tested: NotRequired[bool]
    material_limits: NotRequired[list[str]]


class SavedInspection(TypedDict):
    warnings: list[str]
    models: list[ImportedModel]
    paint_textures: dict[str, PaintTexture]
    renders: list[Render]
    blender_version: str
    vehicle: str
    camera_names: list[str]
    scene_path: str


class FleetBaseline(TypedDict):
    commit: str
    truck_members: dict[str, str]
    preserved_modules: dict[str, str]
    preserved_module_payloads: NotRequired[dict[str, dict[str, str]]]


class ModuleBaseline(TypedDict):
    current: str
    preserved_payloads: dict[str, str]


class ReleaseBaseline(TypedDict):
    source_commit: str
    modules: list[ModuleBaseline]
