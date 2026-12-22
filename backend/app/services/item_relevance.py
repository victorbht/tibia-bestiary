import re
from app.services.delivery_tasks import DELIVERY_TASKS, DELIVERY_TASK_SOURCE


IMBUEMENT_SOURCE = "https://www.tibiawiki.com.br/wiki/Imbuements"
WEEKLY_TASK_SOURCE = "https://www.tibiawiki.com.br/wiki/Categoria:Itens_de_Delivery_Task"


def _canonical_name(value: str) -> str:
    normalized = " ".join(value.casefold().strip().split())
    return re.sub(r"^(?:a|an)\s+", "", normalized)


_IMBUEMENT_GROUPS = {
    "Bash": ("Cyclops Toe", "Ogre Nose Ring", "Warmaster's Wristguards"),
    "Blockade": ("Piece of Scarab Shell", "Brimstone Shell", "Frazzle Skin"),
    "Chop": ("Orc Tooth", "Battle Stone", "Moohtant Horn"),
    "Epiphany": ("Elvish Talisman", "Broken Shamanic Staff", "Strand of Medusa Hair"),
    "Precision": ("Elven Scouting Glass", "Elven Hoof", "Metal Spike"),
    "Punch": ("Tarantula Egg", "Mantassin Tail", "Gold-Brocaded Cloth"),
    "Slash": ("Lion's Mane", "Mooh'tah Shell", "War Crystal"),
    "Electrify": ("Rorc Feather", "Peacock Feather Fan", "Energy Vein"),
    "Frost": ("Frosty Heart", "Seacrest Hair", "Polar Bear Paw"),
    "Reap": ("Pile of Grave Earth", "Demonic Skeletal Hand", "Petrified Scream"),
    "Scorch": ("Fiery Heart", "Green Dragon Scale", "Demon Horn"),
    "Venom": ("Swamp Grass", "Poisonous Slime", "Slime Heart"),
    "Cloud Fabric": ("Wyvern Talisman", "Crawler Head Plating", "Wyrm Scale"),
    "Demon Presence": ("Cultish Robe", "Cultish Mask", "Hellspawn Tail"),
    "Dragon Hide": ("Green Dragon Leather", "Blazing Bone", "Draken Sulphur"),
    "Lich Shroud": ("Flask of Embalming Fluid", "Gloom Wolf Fur", "Mystical Hourglass"),
    "Quara Scale": ("Winter Wolf Fur", "Thick Fur", "Deepling Warts"),
    "Snake Skin": ("Piece of Swampling Wood", "Snake Skin", "Brimstone Fangs"),
    "Featherweight": ("Fairy Wings", "Little Bowl of Myrrh", "Goosebump Leather"),
    "Strike": ("Protective Charm", "Sabretooth", "Vexclaw Talon"),
    "Swiftness": ("Damselfly Wing", "Compass", "Waspoid Wing"),
    "Vampirism": ("Vampire Teeth", "Bloody Pincers", "Piece of Dead Brain"),
    "Vibrancy": ("Wereboar Hooves", "Crystallized Anger", "Quill"),
    "Void": ("Rope Belt", "Silencer Claws", "Some Grimeleech Wings"),
}

IMBUEMENT_ITEMS = {
    _canonical_name(item): imbuement
    for imbuement, items in _IMBUEMENT_GROUPS.items()
    for item in items
}

# The former local subset is replaced with the complete supplied source.
DELIVERY_TASK_QUANTITIES = {_canonical_name(name): quantity for name, quantity in DELIVERY_TASKS.items()}
# Previously verified in the Delivery Task category; absent from this revision's table.
# Preserve its existing tag without inventing a quantity.
DELIVERY_TASK_QUANTITIES.setdefault("wyrm scale", (None, None))
WEEKLY_TASK_ITEMS = set(DELIVERY_TASK_QUANTITIES)


def item_relevance(item_name: str) -> list[dict]:
    key = _canonical_name(item_name)
    tags: list[dict] = []
    imbuement = IMBUEMENT_ITEMS.get(key)
    if imbuement:
        tags.append(
            {
                "key": "imbuement",
                "label": "Imbuement",
                "detail": imbuement,
                "source_url": IMBUEMENT_SOURCE,
            }
        )
    if key in WEEKLY_TASK_ITEMS:
        minimum, maximum = DELIVERY_TASK_QUANTITIES[key]
        quantity_text = f"{minimum}–{maximum} unidades por tarefa" if minimum is not None else "Quantidade não informada na fonte"
        tags.append(
            {
                "key": "weekly_task",
                "label": "Delivery Task",
                "detail": quantity_text,
                "quantity_min": minimum,
                "quantity_max": maximum,
                "source_url": WEEKLY_TASK_SOURCE if key == "wyrm scale" else DELIVERY_TASK_SOURCE,
            }
        )
    if key in {'musk catcher','labyrinth voucher','wheel of cheese','cheese of rot','cheese of plague','cheese of pestilence','pact of greed','condensed greed','ancient key'}:
        from app.services.rattica_reference import ITEMS
        reference=ITEMS.get(key)
        if reference:tags.append({'key':'quest','label':'I Smell a Rat','detail':reference['details']['notes'],'source_url':reference['source_url']})
    return tags
