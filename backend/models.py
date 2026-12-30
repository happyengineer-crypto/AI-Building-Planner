from pydantic import BaseModel, Field
from typing import Dict, List, Literal, Optional


BuildingType = Literal["house", "bungalow", "plaza", "residential"]
RoadSide = Literal["south", "north", "east", "west"]
UnitType = Literal["ft", "m", "yd"]
AreaDisplayUnit = Literal["sqft", "marla", "sqyd", "sqm", "kanal"]
PlazaUpperUse = Literal["offices", "apartments", "shops"]


class PlotRequest(BaseModel):
    plot_width: float = Field(gt=0, description="Frontage width of the plot")
    plot_length: float = Field(gt=0, description="Depth / length of the plot")
    unit: str = Field(default="ft", description="Linear unit: ft, m, or yd")
    marla_standard_sqft: float = Field(
        default=225.0,
        description="Sq ft per Marla: 225 (standard/LDA) or 272.25 (traditional)",
    )
    road_side: RoadSide = "south"
    corner_plot: bool = False


class ProjectRequest(BaseModel):
    project_name: Optional[str] = Field(default="Untitled Building Plan")
    city: str = Field(default="Karachi")
    building_type: str = Field(
        default="house",
        description="house, bungalow, plaza (residential maps to house)",
    )
    plot: PlotRequest
    floors: int = Field(default=2, ge=1, le=10)
    include_basement: bool = False

    # Residential fields
    bedrooms: Optional[int] = Field(default=None, ge=0, le=20)
    bathrooms: Optional[int] = Field(default=None, ge=0, le=25)
    car_parking: Optional[int] = Field(default=None, ge=0, le=30)
    kitchen: Optional[int] = Field(default=None, ge=0, le=6)
    servant_room: Optional[str] = None
    has_lawn: Optional[bool] = None
    has_drawing_room: bool = True
    has_dining_room: bool = True

    # Commercial plaza fields
    shops_per_floor: Optional[int] = Field(default=None, ge=0, le=40)
    offices_per_floor: Optional[int] = Field(default=None, ge=0, le=30)
    plaza_upper_use: PlazaUpperUse = "offices"
    include_lift: bool = True

    # Display & export options
    display_unit: AreaDisplayUnit = "sqft"
    special_requirements: Optional[str] = None


class QuestionRequest(BaseModel):
    answers: Dict = Field(default_factory=dict)
    building_type: Optional[str] = None


class PromptRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=1000)
    current_project: Optional[Dict] = None


class DXFExportRequest(BaseModel):
    project: ProjectRequest
    floor_number: Optional[int] = Field(
        default=None,
        description="Export a single floor (0=basement, 1=ground, 2=first...). None exports all floors.",
    )
    include_furniture: bool = True
    include_dimensions: bool = True
    include_setbacks: bool = True
    include_grid: bool = True


class RoomGeometry(BaseModel):
    id: str
    name: str
    category: str
    x: float
    y: float
    width: float
    height: float
    area_sqft: float
    area_marla: float
    floor: int
    zone: str = "interior"
    notes: Optional[str] = None
    furniture: List[Dict] = Field(default_factory=list)


class DoorGeometry(BaseModel):
    id: str
    x: float
    y: float
    width: float
    orientation: Literal["horizontal", "vertical"]
    hinge: Literal["left", "right"] = "left"
    swing: Literal["in", "out"] = "in"
    door_type: Literal["main", "room", "bath", "shutter", "gate", "double"] = "room"


class WindowGeometry(BaseModel):
    id: str
    x: float
    y: float
    width: float
    orientation: Literal["horizontal", "vertical"]
    window_type: Literal["window", "ventilator", "glazing"] = "window"


class StairGeometry(BaseModel):
    id: str
    x: float
    y: float
    width: float
    height: float
    direction: Literal["up", "down"] = "up"
    orientation: Literal["vertical", "horizontal"] = "vertical"
    is_lift: bool = False
    label: str = "STAIRS UP"


class FloorData(BaseModel):
    floor_number: int
    label: str
    elevation_ft: float
    rooms: List[RoomGeometry]
    doors: List[DoorGeometry]
    windows: List[WindowGeometry]
    stairs: List[StairGeometry]
    columns: List[Dict] = Field(default_factory=list)
    covered_area_sqft: float
    covered_area_marla: float
    open_area_sqft: float
    dimensions: Dict
