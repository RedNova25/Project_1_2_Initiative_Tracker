from fastapi import APIRouter, HTTPException

from app.models.combatant_model import CombatantModel, CharacterClass, get_init_roll, get_dex_init_mod
from app.services.vectordb_service import ingest_combatants, update_combatant_vector, delete_combatants

from collections import OrderedDict

router = APIRouter(
    prefix="/combatants",
    tags=["combatants"]
)

combatant_db: dict[str, CombatantModel] = {}

# create multiple combatants
@router.post("/", status_code=201)
async def create_combatants(combatants: list[CombatantModel]):
    combatants_created: list[CombatantModel] = []
    combatants_failed: list[CombatantModel] = []
    for combatant in combatants:
        if combatant.name in combatant_db:
            combatants_failed.append(combatant)
            continue # skip duplicate names
        combatant_db[combatant.name] = combatant
        combatants_created.append(combatant)

    if len(combatants_created) == 0:
        raise HTTPException(status_code=400, detail="No combatants were created. Either the request was empty or all combatants are already present.")
    ingest_combatants(combatants_created)

    return {
        "message": f"{len(combatants_created)} combatants created successfully. {len(combatants_failed)} combatants are already present.",
        "created_combatants": combatants
    }

# Get every character's initiative roll, sorted from highest to lowest. Include character's name, initiative roll, then all other info.
@router.get("/", status_code=200)
async def get_combatants_and_rolls():
    if len(combatant_db) == 0:
        raise HTTPException(status_code=404, detail="No combatants have been created.")

    combatants_with_rolls = []
    for combatant in combatant_db.values():
        combatant_dict = OrderedDict(combatant.model_dump())
        del combatant_dict["dex_score"], combatant_dict["char_class"]
        dex_init_mod = get_dex_init_mod(combatant.dex_score)
        combatant_dict["dex_init_mod"] = dex_init_mod
        combatant_dict.move_to_end("other_init_mod")
        combatant_dict["init_roll"] = get_init_roll()
        combatant_dict["initiative"] = combatant_dict["init_roll"] + dex_init_mod + combatant.other_init_mod
        combatant_dict.move_to_end("initiative", last=False) # move initiative roll to the front
        combatants_with_rolls.append(combatant_dict)
    # sort by init_roll, highest to lowest
    combatants_with_rolls.sort(key=lambda x: x["initiative"], reverse=True)
    return combatants_with_rolls

# get a specific combatant's info by name
@router.get("/{name}", status_code=200)
async def get_combatant(name: str):
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be retrieved.")
    return combatant_db[name]

# delete all combatants
@router.delete("/", status_code=200)
async def delete_all_combatants():
    length = len(combatant_db)
    delete_combatants(list(combatant_db.values()))
    combatant_db.clear()
    return {
        "message": f"All {length} combatants deleted successfully."
    }

# delete a specific combatant by name
@router.delete("/{name}", status_code=200)
async def delete_combatant(name: str):
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be deleted.")
    removed_combatant = combatant_db.pop(name)
    delete_combatants([removed_combatant])
    return {
        "message": f"Combatant '{name}' deleted successfully.",
        "deleted_combatant": removed_combatant
    }

# replace all of a combatant's info by name
@router.put("/{name}", status_code=200)
async def replace_all_combatant_info(name: str, updated_combatant: CombatantModel):
    # validate that the updated combatant's name matches the path variable
    if updated_combatant.name != name:
        raise HTTPException(status_code=400, detail=f"Combatant name in the request body ('{updated_combatant.name}') does not match the name in the path ('{name}').")
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be updated.")
    combatant_db[name] = updated_combatant
    ingest_combatants([updated_combatant])
    return {
        "message": f"Combatant '{name}' updated successfully.",
        "updated_combatant": updated_combatant
    }

# replace just the combatant's dex_score by name
@router.patch("/{name}/dex_score", status_code=200)
async def update_combatant_dex_score(name: str, dex_score: int):
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be updated.")
    combatant_db[name].dex_score = dex_score
    ingest_combatants([combatant_db[name]])
    return {
        "message": f"Combatant '{name}'s Dexterity modifier updated successfully.",
        "updated_combatant": combatant_db[name]
    }

# replace just the combatant's other_init_mod by name
@router.patch("/{name}/other_init_mod", status_code=200)
async def update_combatant_other_init_mod(name: str, other_init_mod: int):
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be updated.")
    combatant_db[name].other_init_mod = other_init_mod
    ingest_combatants([combatant_db[name]])
    return {
        "message": f"Combatant '{name}'s other initiative modifier updated successfully.",
        "updated_combatant": combatant_db[name]
    }

# replace just the combatant's char_class by name
@router.patch("/{name}/char_class", status_code=200)
async def update_combatant_char_class(name: str, char_class: CharacterClass):
    if name not in combatant_db:
        raise HTTPException(status_code=404, detail=f"Combatant with name '{name}' not found; cannot be updated.")
    combatant_db[name].char_class = char_class
    ingest_combatants([combatant_db[name]])
    return {
        "message": f"Combatant '{name}'s class updated successfully.",
        "updated_combatant": combatant_db[name]
    }
