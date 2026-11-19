from .characters import router as characters_router
from .creatures import router as creatures_router
from .bestiary import router as bestiary_router
from .hunts import router as hunts_router
from .hunt_planner import router as hunt_planner_router
from .paw_fur import router as paw_fur_router
from .bosstiary import router as bosstiary_router

__all__ = [
    "characters_router",
    "creatures_router",
    "bestiary_router",
    "hunts_router",
    "hunt_planner_router",
    "paw_fur_router",
    "bosstiary_router",
]
