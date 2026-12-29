"""Unified color books for messy-pot redesign (<= 64 slots each, matching slot/63 encoding).

Palettes harmonize directly with existing antigravity/shop-1-all (1-1..1-4),
antigravity/shop-2-all (2-1..2-6), and assets/glb/ingredients/foods.json.
"""

from __future__ import annotations

# ─────────────────────── FOOD / WARE / TABLE / EQUIPMENT BOOK (64 slots max) ───────────────────────

SHARED_PALETTE: dict[str, str] = {
    # Ceramic & tableware
    "glaze": "#fbf3e6",
    "glazeWarm": "#ead3b2",
    "glazeOut": "#f4e7d2",
    "clay": "#b58660",
    "indigo": "#3d5e82",
    "indigoDeep": "#28405a",
    "sage": "#9db497",
    "sageDark": "#6c866b",
    "soiled": "#9b8c79",
    "soiledDark": "#756554",
    # Feast crimson & gold
    "crimson": "#c8322c",
    "crimsonDeep": "#8f1f1b",
    "gold": "#e8b94d",
    "goldDeep": "#bd892c",
    # Wood ladder (distinct light->dark tones for 1/2/4/6P tables!)
    "woodPale": "#e8cda3",   # 1P solo table (lightest honey birch)
    "woodLight": "#cc9d6a",  # 2P round/square table (medium warm oak)
    "woodMid": "#9e6b40",    # 4P long table (dark walnut)
    "woodDark": "#55341c",   # 6P long table (deepest espresso rosewood)
    # Metal, glass & equipment
    "metal": "#d4dadb",
    "metalDark": "#8b989e",
    "iron": "#474a4d",
    "glass": "#cfe7ee",
    "glassIce": "#a8d3e2",
    "coolLight": "#e4f7fc",
    "kraft": "#d7ad73",
    "kraftDark": "#b0844a",
    "paper": "#fff8ea",
    "coral": "#de644f",
    "coralDeep": "#b34332",
    "teal": "#538fa1",
    "tealDeep": "#376574",
    "amber": "#df9638",
    "amberDeep": "#b56a1c",
    "mint": "#a5d4bd",
    "cream": "#f6ecd6",
    # Ingredients & foods
    "rice": "#fffaf0",
    "riceWarm": "#eedac0",
    "dough": "#f0d39d",
    "crust": "#d9933c",
    "crustDark": "#9e5c21",
    "toast": "#e7b977",
    "noodle": "#f2da9c",
    "noodleCook": "#e3bb69",
    "broth": "#e4be6c",
    "brothBeef": "#7e3218",
    "sauce": "#4a2010",
    "sauceThin": "#87431f",
    "porkRaw": "#ea948d",
    "porkCook": "#a85c2d",
    "beefRaw": "#b93d3b",
    "beefCook": "#632b18",
    "eggWhite": "#fff7e8",
    "yolk": "#ffb829",
    "green": "#4f9a45",
    "greenPale": "#c8e59d",
    "greenDeep": "#2b6731",
    "nori": "#2a3b2c",
    "tomato": "#e3422e",
    "centuryEgg": "#3b3a2e",
    "centuryYolk": "#5e6a47",
    "teaBlack": "#9c3b1e",
    "winterMelon": "#cf862a",
    "soyMilk": "#faf0d7",
    "radish": "#fbcf4a",
}

assert len(SHARED_PALETTE) == 64, f"Expected <=64 slots, got {len(SHARED_PALETTE)}"

SHARED_BLEND: dict[str, str] = {
    "glaze": "glazeWarm",
    "glazeOut": "glazeWarm",
    "indigo": "indigoDeep",
    "sage": "sageDark",
    "soiled": "soiledDark",
    "crimson": "crimsonDeep",
    "gold": "goldDeep",
    "woodPale": "woodLight",
    "woodLight": "woodMid",
    "woodMid": "woodDark",
    "woodDark": "iron",
    "metal": "metalDark",
    "glass": "glassIce",
    "kraft": "kraftDark",
    "coral": "coralDeep",
    "teal": "tealDeep",
    "amber": "amberDeep",
    "rice": "riceWarm",
    "dough": "crust",
    "crust": "crustDark",
    "toast": "crust",
    "noodle": "noodleCook",
    "broth": "amber",
    "brothBeef": "sauce",
    "sauce": "sauceThin",
    "porkRaw": "paper",
    "porkCook": "sauce",
    "beefRaw": "crimsonDeep",
    "beefCook": "sauce",
    "yolk": "amber",
    "green": "greenDeep",
    "greenPale": "green",
    "tomato": "crimsonDeep",
    "centuryEgg": "centuryYolk",
    "teaBlack": "sauce",
    "winterMelon": "amberDeep",
    "soyMilk": "glazeWarm",
    "mint": "sage",
    "cream": "glazeWarm",
}

SHARED_GLOSS: dict[str, float] = {
    "glaze": 0.78,
    "glazeWarm": 0.72,
    "glazeOut": 0.70,
    "clay": 0.12,
    "indigo": 0.72,
    "indigoDeep": 0.65,
    "sage": 0.58,
    "sageDark": 0.52,
    "soiled": 0.42,
    "soiledDark": 0.35,
    "crimson": 0.42,
    "crimsonDeep": 0.32,
    "gold": 0.85,
    "goldDeep": 0.75,
    "woodPale": 0.36,
    "woodLight": 0.36,
    "woodMid": 0.34,
    "woodDark": 0.32,
    "metal": 0.82,
    "metalDark": 0.72,
    "iron": 0.46,
    "glass": 0.94,
    "glassIce": 0.92,
    "coolLight": 0.75,
    "kraft": 0.14,
    "kraftDark": 0.12,
    "paper": 0.16,
    "coral": 0.56,
    "coralDeep": 0.48,
    "teal": 0.58,
    "tealDeep": 0.52,
    "amber": 0.88,
    "amberDeep": 0.82,
    "mint": 0.45,
    "cream": 0.30,
    "rice": 0.44,
    "riceWarm": 0.38,
    "dough": 0.20,
    "crust": 0.32,
    "crustDark": 0.25,
    "toast": 0.22,
    "noodle": 0.48,
    "noodleCook": 0.62,
    "broth": 0.98,
    "brothBeef": 0.98,
    "sauce": 1.0,
    "sauceThin": 0.95,
    "porkRaw": 0.62,
    "porkCook": 0.92,
    "beefRaw": 0.68,
    "beefCook": 0.90,
    "eggWhite": 0.52,
    "yolk": 1.0,
    "green": 0.42,
    "greenPale": 0.38,
    "greenDeep": 0.34,
    "nori": 0.16,
    "tomato": 0.88,
    "centuryEgg": 0.96,
    "centuryYolk": 0.68,
    "teaBlack": 0.96,
    "winterMelon": 0.96,
    "soyMilk": 0.62,
    "radish": 0.64,
}


def shared_book() -> dict:
    return {
        "slots": list(SHARED_PALETTE.keys()),
        "palette": SHARED_PALETTE,
        "blend": SHARED_BLEND,
        "gloss": SHARED_GLOSS,
    }


# ─────────────────────── SHOP SHELL BOOK (63 slots, matching existing shops/*.json) ───────────────────────

SHOP_SLOTS: list[str] = [
    "wall", "wallDeep", "wain", "wainDeep", "wainB", "trim", "trimDeep", "reveal",
    "cap", "capDeep", "tile", "tileB", "grout", "brick", "brickB", "brickDeep",
    "mortar", "kick", "cab", "cabDeep", "cabDoor", "top", "topDeep", "knob",
    "glass", "glassDeep", "shine", "wood", "woodDark", "woodPale", "metal", "metalDark",
    "iron", "leaf", "leafDark", "leafB", "petalA", "petalB", "petalC", "pot",
    "potDeep", "slate", "chalk", "rope", "lamp", "lampDeep", "bulb", "pave",
    "paveB", "paveDeep", "road", "roadDeep", "line", "grass", "grassDeep", "water",
    "waterDeep", "foam", "red", "gold", "crisp", "ember", "cloth",
]
assert len(SHOP_SLOTS) == 63

BASE_SHOP_PAL: dict[str, str] = {
    "wall": "#e7e6d6", "wallDeep": "#c9c7b0",
    "wain": "#9aab93", "wainDeep": "#7b8d75", "wainB": "#a7b69f",
    "trim": "#f1e8d6", "trimDeep": "#cfc4ad", "reveal": "#efe5d0",
    "cap": "#a08a6c", "capDeep": "#76634a",
    "tile": "#eef0e6", "tileB": "#dfe5d8", "grout": "#b9bfae",
    "brick": "#bd8465", "brickB": "#ab7457", "brickDeep": "#8d5c45", "mortar": "#d9c6ac",
    "kick": "#5f5147",
    "cab": "#a3b39c", "cabDeep": "#80917a", "cabDoor": "#afbea8",
    "top": "#99704f", "topDeep": "#6f4d35", "knob": "#d2ac62",
    "glass": "#cfe3e6", "glassDeep": "#9dc2ca", "shine": "#f7fbfc",
    "wood": "#b8956e", "woodDark": "#7d5d43", "woodPale": "#dfc49e",
    "metal": "#c9d0d2", "metalDark": "#8f989c", "iron": "#4e4d4b",
    "leaf": "#7ba065", "leafDark": "#4f7142", "leafB": "#97b57d",
    "petalA": "#efb48e", "petalB": "#f8ebcb", "petalC": "#d9705a",
    "pot": "#b87451", "potDeep": "#834c31",
    "slate": "#4c5156", "chalk": "#dce4dc",
    "rope": "#c4a673", "lamp": "#d29148", "lampDeep": "#925e29", "bulb": "#fff2c4",
    "pave": "#c0bfb9", "paveB": "#b0afa8", "paveDeep": "#8d8c84",
    "road": "#50555c", "roadDeep": "#373c42", "line": "#edece0",
    "grass": "#8ca670", "grassDeep": "#698251",
    "water": "#6ea0b2", "waterDeep": "#4a7585", "foam": "#f5f1e8",
    "red": "#cb4838", "gold": "#e8ba50", "crisp": "#c7823d", "ember": "#f08538",
    "cloth": "#e7d5b2",
}

SHOP_BLEND: dict[str, str] = {
    "wall": "wallDeep", "wallDeep": "paveDeep", "wain": "wainDeep", "wainB": "wainDeep",
    "trim": "trimDeep", "reveal": "wallDeep", "cap": "capDeep",
    "tile": "tileB", "tileB": "grout", "brick": "brickDeep", "brickB": "brickDeep", "mortar": "brickDeep",
    "cab": "cabDeep", "cabDoor": "cabDeep", "cabDeep": "kick", "top": "topDeep",
    "glass": "glassDeep", "wood": "woodDark", "woodPale": "wood", "metal": "metalDark",
    "leaf": "leafDark", "leafB": "leafDark", "petalA": "petalC", "petalB": "gold", "petalC": "red",
    "pot": "potDeep", "rope": "wood", "lamp": "lampDeep", "bulb": "gold",
    "pave": "paveDeep", "paveB": "paveDeep", "road": "roadDeep", "grass": "grassDeep",
    "water": "waterDeep", "red": "brickDeep", "gold": "crisp", "ember": "gold",
    "cloth": "trimDeep", "chalk": "slate", "slate": "kick", "foam": "water",
}

SHOP_GLOSS: dict[str, float] = {
    "wall": 0.12, "wain": 0.36, "wainB": 0.34, "wainDeep": 0.28,
    "trim": 0.40, "trimDeep": 0.32, "reveal": 0.18, "cap": 0.34, "capDeep": 0.26,
    "tile": 0.62, "tileB": 0.56, "brick": 0.10, "brickB": 0.10, "mortar": 0.08,
    "cab": 0.40, "cabDoor": 0.44, "cabDeep": 0.32, "top": 0.40, "topDeep": 0.32, "knob": 0.85,
    "glass": 0.90, "glassDeep": 0.90, "shine": 0.92,
    "wood": 0.32, "woodDark": 0.26, "woodPale": 0.34,
    "metal": 0.82, "metalDark": 0.70, "iron": 0.46,
    "leaf": 0.24, "leafB": 0.22, "petalA": 0.14, "petalB": 0.14, "petalC": 0.14,
    "pot": 0.20, "slate": 0.12, "lamp": 0.56, "lampDeep": 0.48, "bulb": 0.55,
    "pave": 0.14, "paveB": 0.12, "road": 0.10, "roadDeep": 0.10,
    "water": 0.62, "waterDeep": 0.60, "red": 0.45, "gold": 0.70, "cloth": 0.08, "foam": 0.30, "line": 0.12,
}


def shop_book(venue: str, palette_override: dict[str, str], extra: dict | None = None) -> dict:
    pal = {**BASE_SHOP_PAL, **palette_override}
    out = {
        "venue": venue,
        "slots": SHOP_SLOTS,
        "palette": pal,
        "blend": SHOP_BLEND,
        "gloss": SHOP_GLOSS,
    }
    if extra:
        out.update(extra)
    return out


# ── Distinct palettes for all 12 shops (strong grayscale & color separation!) ──

PAL_11 = {
    # 1-1 第一碗湯: warm sunlit street-corner wood stall, light concrete, steel shutter backdrop
    "wall": "#e2d8c5", "wallDeep": "#b7ac97", "wain": "#aca290", "wainB": "#c2b9a7", "wainDeep": "#7a7162",
    "tile": "#d5d1c6", "tileB": "#c9c4b8", "grout": "#aba598",
    "wood": "#b97f47", "woodDark": "#6f4725", "woodPale": "#e8c897",
    "brick": "#ba8060", "brickB": "#9d6649", "brickDeep": "#744630",
    "metal": "#c2c9ce", "metalDark": "#7c868e",
    "cloth": "#f0e1c2", "trim": "#f8f2e4", "pave": "#c7c5bc", "paveB": "#b8b6ad",
    "road": "#50555c", "roadDeep": "#383c42", "red": "#cf4d38", "gold": "#eab94f",
    "cap": "#908575", "capDeep": "#635a4e", "lamp": "#cc863e",
}

PAL_12 = {
    # 1-2 麵攤開張: forest-green arcade pillars, terracotta-cream floral tile corridor, blue-grey awning
    "wall": "#e9e7dd", "wallDeep": "#bdbcb2", "wain": "#265943", "wainB": "#367358", "wainDeep": "#193c2d",
    "tile": "#e8ede4", "tileB": "#d5dfd3", "grout": "#9fb19e",
    "pave": "#c9b399", "paveB": "#b3997d", "paveDeep": "#876e56",
    "cloth": "#6a8ba0", "trim": "#f5efe0", "cap": "#3d5e51", "capDeep": "#263d34",
    "brick": "#a87259", "brickB": "#8e5c45", "wood": "#a7794e", "woodDark": "#5f4126",
    "road": "#4a4e54", "roadDeep": "#33373d", "water": "#567d92", "red": "#c44536",
}

PAL_13 = {
    # 1-3 坐滿了: old-house warm yellow plaster, dark forest wainscot, rich DARK walnut floor, red hex kitchen feel
    "wall": "#efe0b8", "wallDeep": "#cab583", "wain": "#2c5742", "wainB": "#3a6b53", "wainDeep": "#1d3b2c",
    "tile": "#8b6344", "tileB": "#755136", "grout": "#5b3e28",   # dark walnut dining planks
    "pave": "#aa6452", "paveB": "#945343", "paveDeep": "#6e392d",  # warm terracotta old-house kitchen tile
    "wood": "#9e6b3f", "woodDark": "#54351d", "woodPale": "#d6b084",
    "brick": "#a95d46", "brickB": "#8f4a37", "brickDeep": "#653123",
    "road": "#9d9589", "roadDeep": "#7a7267", "trim": "#f2e5c6",
    "cap": "#6e4e35", "capDeep": "#4a3322", "red": "#cb4833", "cloth": "#d9b984",
}

PAL_14 = {
    # 1-4 後巷廚房: gritty slate-blue corrugated tin kitchen (left) vs bright ivory-sage hall (right)
    "wall": "#98a6b2", "wallDeep": "#6e7c89", "wain": "#49657d", "wainB": "#667e93", "wainDeep": "#314557",
    "tile": "#f0ece0", "tileB": "#dfe5da", "grout": "#b4beae",   # bright dining hall floor
    "pave": "#676b70", "paveB": "#585c61", "paveDeep": "#3e4246",  # wet-smooth dark alley cement kitchen floor!
    "trim": "#ede5d4", "cab": "#5d7a88", "cap": "#4e5c66", "capDeep": "#323c44",
    "metal": "#c7cfd4", "metalDark": "#7d8890", "iron": "#3b3e42",
    "wood": "#b9895a", "woodDark": "#6e4a2b", "woodPale": "#e3c59a",
    "red": "#d05a39", "lamp": "#e89238", "bulb": "#ffe09a", "cloth": "#e7d3ad",
}

PAL_15 = {
    # 1-5 樓中樓: sunlit terracotta-brick piers + teal-mint shophouse tile + warm honey-oak beams
    "wall": "#efe7d7", "wallDeep": "#cfc4af", "wain": "#3f7e78", "wainB": "#589892", "wainDeep": "#285753",
    "tile": "#e3d6be", "tileB": "#d4c4a6", "grout": "#b2a082",   # warm terrazzo 2F floor
    "pave": "#c8c5bc", "paveB": "#b8b4aa", "paveDeep": "#8f8b81",  # smooth 1F kitchen concrete
    "brick": "#b86b4d", "brickB": "#9d563c", "brickDeep": "#723a26",
    "wood": "#b87f47", "woodDark": "#6c4523", "woodPale": "#e6c695",
    "cap": "#5a4636", "capDeep": "#3d2f24", "trim": "#f7efe0",
    "road": "#5a5f64", "roadDeep": "#3f4348", "red": "#cf5a3c", "gold": "#e8b64d",
}

PAL_16 = {
    # 1-6 巷口黃金夜: twilight indigo-slate night exterior + deep crimson banquet trim + glowing amber lanterns
    "wall": "#475068", "wallDeep": "#303648", "wain": "#8a2826", "wainB": "#a33a35", "wainDeep": "#5b1716",
    "tile": "#8e7356", "tileB": "#7c6248", "grout": "#5c4632",   # warm lantern-lit banquet timber
    "pave": "#6c6760", "paveB": "#5b5650", "paveDeep": "#3d3935",  # night stone alley kitchen
    "brick": "#6f4b44", "brickB": "#5a3c37", "brickDeep": "#3f2926",
    "wood": "#8f542d", "woodDark": "#4b2914", "woodPale": "#c99762",
    "cap": "#392222", "capDeep": "#261616", "trim": "#e6c897",
    "road": "#2a2f3a", "roadDeep": "#1c2029", "line": "#c9b984",
    "red": "#d9372c", "gold": "#ffcb47", "bulb": "#ffe99e", "lamp": "#e66f28", "lampDeep": "#a33a1a",
}

PAL_21 = {
    # 2-1 鐵門拉開: sunny cream-white tile + warm terracotta-ochre fascia + teal-grey steel rolling shutter
    "wall": "#f7efd9", "wallDeep": "#d6c8a8", "wain": "#d9823b", "wainB": "#e59c57", "wainDeep": "#a65922",
    "tile": "#f2ece0", "tileB": "#e4dcc9", "grout": "#c9bfa8",
    "pave": "#c6c3ba", "paveB": "#b4b0a5", "paveDeep": "#8f8b80",
    "metal": "#6e8896", "metalDark": "#4b626e",   # teal-grey rolling shutter!
    "wood": "#c99762", "woodDark": "#855b33", "woodPale": "#ead0aa",
    "cap": "#8c4f28", "capDeep": "#61351a", "trim": "#fbf6ea",
    "road": "#5a5f64", "roadDeep": "#3d4146", "red": "#de5a3f", "gold": "#f0c24d",
}

PAL_22 = {
    # 2-2 早八的隊伍: crisp cobalt-sky blue corner shop + super bright pale terrazzo floor
    "wall": "#f2f5f8", "wallDeep": "#cad5df", "wain": "#3b76a8", "wainB": "#548fc2", "wainDeep": "#244e73",
    "tile": "#e9eff4", "tileB": "#dce6ef", "grout": "#bdd0df",
    "pave": "#b6bfc6", "paveB": "#a3aeb7", "paveDeep": "#7a8690",
    "cloth": "#3b76a8", "trim": "#f9fbfc", "cap": "#244e73", "capDeep": "#18344e",
    "wood": "#cb9f6e", "woodDark": "#7d5b3b", "woodPale": "#ebd5b6",
    "road": "#525860", "roadDeep": "#393e45", "red": "#e3684a", "gold": "#f2c657",
}

PAL_23 = {
    # 2-3 路邊機車: warm golden-ochre + walnut-brown diner walls + sandstone arcade + dark asphalt road!
    "wall": "#f0d49b", "wallDeep": "#cfa966", "wain": "#7d5030", "wainB": "#94623d", "wainDeep": "#52321c",
    "tile": "#eedec0", "tileB": "#e1cda6", "grout": "#c2ac85",   # shop interior warm cream floor
    "pave": "#c8b393", "paveB": "#b8a07e", "paveDeep": "#8b765a",  # 2-cell sandstone arcade corridor!
    "brick": "#b06a4c", "brickB": "#94563d", "brickDeep": "#6a3a27",
    "wood": "#9f6b3c", "woodDark": "#59381d", "woodPale": "#dfc096",
    "cap": "#5a3c24", "capDeep": "#3d2817", "trim": "#f7ebd4",
    "road": "#484d54", "roadDeep": "#30343a", "line": "#f2f0e4",  # dark asphalt road + white bay lines
    "red": "#d64e38", "gold": "#edb947", "cloth": "#b8503a",
}

PAL_24 = {
    # 2-4 前後場: fresh sage-mint cafe + birch-wood seating planks + clean pale-terracotta prep floor
    "wall": "#eaf0e8", "wallDeep": "#c2cfc0", "wain": "#568a6d", "wainB": "#6ea184", "wainDeep": "#39614b",
    "tile": "#f2f3ed", "tileB": "#e1e8de", "grout": "#bac7b6",   # crisp front griddle bay tile
    "pave": "#c9a87c", "paveB": "#b99567", "paveDeep": "#8e6e48",  # warm birch dining hall floor
    "brick": "#c68e6a", "brickB": "#b07958", "brickDeep": "#86573d",
    "wood": "#bd9062", "woodDark": "#755232", "woodPale": "#e6cba8",
    "cap": "#416852", "capDeep": "#2c4838", "trim": "#f7f6ee",
    "grass": "#7ca362", "grassDeep": "#587a42", "red": "#df6b4e", "gold": "#eac25c",
}

PAL_25 = {
    # 2-5 校門口: sunny butter-yellow corner shop + coral-cream awning + sunlit stone school courtyard + sage gate
    "wall": "#f7e7b4", "wallDeep": "#dac27e", "wain": "#d96a4e", "wainB": "#e5856a", "wainDeep": "#a64530",
    "tile": "#f2ede2", "tileB": "#e6dfd0", "grout": "#c7bea9",   # left shop interior floor
    "pave": "#d2cbc0", "paveB": "#c2bab0", "paveDeep": "#9a9287",  # right school courtyard stone plaza
    "brick": "#c48466", "brickB": "#a86c51", "brickDeep": "#7a4a35",
    "water": "#619374", "waterDeep": "#3f6a50",  # school gate wrought-iron sage green!
    "wood": "#c4945e", "woodDark": "#7b5530", "woodPale": "#ebd1a7",
    "cap": "#619374", "capDeep": "#3f6a50", "trim": "#faf3e3",
    "cloth": "#d96a4e", "grass": "#7da85c", "grassDeep": "#53783b",
    "red": "#d84c3c", "gold": "#f0c14b",
}

PAL_26 = {
    # 2-6 週末早午餐: Scandinavian-Taiwanese navy-charcoal steel mullion + cream stucco + honey oak upper floor
    "wall": "#f4efe4", "wallDeep": "#d2c9b6", "wain": "#34495e", "wainB": "#465e78", "wainDeep": "#223140",
    "tile": "#e3cfa8", "tileB": "#d5be93", "grout": "#b39a6f",   # warm honey-oak 2F brunch floor
    "pave": "#eaebe6", "paveB": "#d8dcd5", "paveDeep": "#afb6ad",  # bright airy 1F terrazzo
    "wood": "#b98855", "woodDark": "#6b4728", "woodPale": "#e8cfa9",
    "cap": "#2d3f52", "capDeep": "#1d2936", "trim": "#fbf7ef",
    "metal": "#5c7084", "metalDark": "#3b4a59",
    "brick": "#a97d64", "brickB": "#916750", "brickDeep": "#664535",
    "cloth": "#34495e", "grass": "#7ba368", "grassDeep": "#547545",
    "red": "#d25e4a", "gold": "#eabf57",
}

SHOP_PALETTES = {
    "1-1": ("alley-diner", PAL_11),
    "1-2": ("alley-diner", PAL_12),
    "1-3": ("alley-diner", PAL_13),
    "1-4": ("alley-diner", PAL_14),
    "1-5": ("alley-diner", PAL_15),
    "1-6": ("alley-diner", PAL_16),
    "2-1": ("breakfast-shop", PAL_21),
    "2-2": ("breakfast-shop", PAL_22),
    "2-3": ("breakfast-shop", PAL_23),
    "2-4": ("breakfast-shop", PAL_24),
    "2-5": ("breakfast-shop", PAL_25),
    "2-6": ("breakfast-shop", PAL_26),
}
