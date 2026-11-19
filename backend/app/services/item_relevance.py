import re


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

# Verified against TibiaWiki's Delivery Task item category (snapshot 2026-09-21).
# These are the entries currently observed in the local hunt history; the list can
# be extended without changing the tracker contract.
WEEKLY_TASK_ITEMS = {
    _canonical_name(item)
    for item in (
        "Ancient Stone", "Angelic Axe", "Banana Sash", "Basalt Figurine", "Battle Shield",
        "Black Shield", "Blood Preservation", "Boggy Dreads", "Bola", "Bone Fetish",
        "Bonecarving Knife", "Bony Tail", "Book of Necromantic Rituals", "Broadsword",
        "Broken Gladiator Shield", "Broken Halberd", "Centipede Leg", "Cheese Cutter",
        "Cheesy Figurine", "Colourful Feather", "Colourful Snail Shell", "Compound Eye",
        "Crystal Sword", "Crystalline Spikes", "Damselfly Eye", "Dandelion Seeds",
        "Deepling Ridge", "Deeptags", "Double Axe", "Dowser", "Dragon's Tail", "Dung Ball",
        "Earflap", "Elder Bonelord Tentacle", "Elven Astral Observer", "Fir Cone", "Focus Cape",
        "Gauze Bandage", "Glob of Acid Slime", "Glob of Tar", "Glorious Axe", "Gold Tooth",
        "Green Bandage", "Guardian Shield", "Halberd", "Half-Digested Stones", "Half-Eaten Brain",
        "Heavy Machete", "Hibiscus Dress", "Hydra Head", "Infernoid Ember",
        "Key to the Drowned Library", "Knight Legs", "Kongra's Shoulderpad", "Lancer Beetle Shell",
        "Lizard Tail", "Lump of Earth", "Magma Clump", "Mammoth Tusk", "Mammoth Whopper",
        "Mutated Bat Ear", "Mutated Flesh", "Mutated Rat Tail", "Ogre Ear Stud", "Orcish Axe",
        "Orcish Gear", "Piece of Warrior Armor", "Plate Legs", "Quara Bone", "Quara Eye",
        "Quara Pincers", "Quara Tentacle", "Ratana", "Raw Meat", "Rotten Piece of Cloth",
        "Sandcrawler Shell", "Scimitar", "Scroll of Heroic Deeds", "Shaggy Tail",
        "Shamanic Talisman", "Shimmering Beetles", "Single Human Eye", "Skull Fetish", "Sliver",
        "Small Flask of Eyedrops", "Spellsinger's Seal", "Spiked Iron Ball", "Spiky Club",
        "Stone Wing", "Strange Helmet", "Striped Fur", "Sulphurous Stone", "Swampling Club",
        "Swarmer Antenna", "Taurus Mace", "Terramite Legs", "Thorn", "Tooth File",
        "Vampire's Cape Chain", "Venison", "Waspoid Claw", "Werebadger Claws", "Werebadger Skull",
        "Widow's Mandibles", "Wild Flowers", "Witch Broom", "Wyrm Scale",
    )
}


def item_relevance(item_name: str) -> list[dict[str, str]]:
    key = _canonical_name(item_name)
    tags: list[dict[str, str]] = []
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
        tags.append(
            {
                "key": "weekly_task",
                "label": "Weekly Task",
                "detail": "Item de delivery semanal",
                "source_url": WEEKLY_TASK_SOURCE,
            }
        )
    return tags
