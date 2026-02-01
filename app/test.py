from models.combatant_model import CombatantModel, get_init_roll

a = CombatantModel(name="Test", dex_score=2)
a_dict = a.model_dump()
a_dict["init_roll"] = get_init_roll()
print(a_dict)