from fastapi import APIRouter
from app.services.world_map import map_catalog
router = APIRouter(prefix='/world-map', tags=['world-map'])

@router.get('')
def get_map_catalog():
    return map_catalog()
