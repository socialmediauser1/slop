"""Shared plague presets and helpers.

The app now uses named plague archetypes with mechanics, instead of exposing
per-disease tuning numbers directly in the UI.
"""

DEFAULT_PLAGUE_ID = "sporefall"

BASE_CONFIG = {
    "cell_count": 180,
    "immune_count": 8,
    "immune_speed": 1.35,
    "duration_seconds": 60,
    "fps": 60,
    "resolution": [1080, 1920],
    "spread_rate": 0.010,
    "kill_rate": 0.003,
}

PLAGUES = {
    "sporefall": {
        "name": "Sporefall",
        "tagline": "Dead infected cells burst into spores.",
        "abilities": [
            "Each infected death sprays spores into nearby cells.",
            "Immune kills can trigger chain reactions in dense clusters.",
            "Starts slow, then blooms once bodies pile up.",
        ],
        "config": {
            "spread_rate": 0.008,
            "kill_rate": 0.003,
            "immune_count": 8,
            "immune_speed": 1.35,
        },
        "traits": {
            "death_burst_radius": 54,
            "death_burst_chance": 0.62,
        },
    },
    "phantom_fever": {
        "name": "Phantom Fever",
        "tagline": "Infected cells fade out of immune sight.",
        "abilities": [
            "Cloaked infected vanish from immune targeting.",
            "Hidden cells drift faster and open side breaches.",
            "The swarm reappears in sharp, uneven bursts.",
        ],
        "config": {
            "spread_rate": 0.010,
            "kill_rate": 0.002,
            "immune_count": 8,
            "immune_speed": 1.4,
        },
        "traits": {
            "cloak_cycle": 170,
            "cloak_duration": 80,
            "cloak_reveal_radius": 34,
            "cloak_speed_boost": 1.55,
        },
    },
    "howl_pox": {
        "name": "Howl Pox",
        "tagline": "Predator cells lunge at healthy targets in packs.",
        "abilities": [
            "Infected hunt nearby healthy cells instead of drifting.",
            "Pack bonus accelerates clustered lunges.",
            "One cracked flank can collapse the whole arena.",
        ],
        "config": {
            "spread_rate": 0.007,
            "kill_rate": 0.004,
            "immune_count": 7,
            "immune_speed": 1.35,
        },
        "traits": {
            "hunt_radius": 170,
            "hunt_speed": 1.9,
            "pack_radius": 74,
            "pack_speed_bonus": 0.35,
        },
    },
}

PLAGUE_ORDER = tuple(PLAGUES.keys())


def get_plague(plague_id):
    return PLAGUES.get(plague_id, PLAGUES[DEFAULT_PLAGUE_ID])


def plague_id_from_name(name):
    if not name:
        return DEFAULT_PLAGUE_ID
    lowered = name.strip().lower()
    for plague_id, plague in PLAGUES.items():
        if plague["name"].lower() == lowered:
            return plague_id
    return DEFAULT_PLAGUE_ID


def build_config(plague_id=DEFAULT_PLAGUE_ID, **overrides):
    plague_id = plague_id if plague_id in PLAGUES else DEFAULT_PLAGUE_ID
    plague = PLAGUES[plague_id]
    config = dict(BASE_CONFIG)
    config.update(plague["config"])
    config["plague_id"] = plague_id
    config["disease"] = plague["name"]
    config["plague_tagline"] = plague["tagline"]
    config["plague_abilities"] = list(plague["abilities"])
    config["plague_traits"] = dict(plague["traits"])
    config.update(overrides)
    if "resolution" in config:
        config["resolution"] = list(config["resolution"])
    return config


def normalize_config(config):
    source = dict(config or {})
    plague_id = source.get("plague_id")
    if plague_id not in PLAGUES:
        plague_id = plague_id_from_name(source.get("disease"))

    if plague_id in PLAGUES:
        resolved = build_config(plague_id)
        for key, value in source.items():
            if key == "plague_traits":
                merged_traits = dict(resolved["plague_traits"])
                merged_traits.update(value)
                resolved["plague_traits"] = merged_traits
            elif key in ("plague_tagline", "plague_abilities", "disease"):
                continue
            else:
                resolved[key] = value
        resolved["disease"] = get_plague(plague_id)["name"]
        resolved["plague_tagline"] = get_plague(plague_id)["tagline"]
        resolved["plague_abilities"] = list(get_plague(plague_id)["abilities"])
        return resolved

    fallback = dict(BASE_CONFIG)
    fallback.update(source)
    if "resolution" in fallback:
        fallback["resolution"] = list(fallback["resolution"])
    fallback.setdefault("plague_id", DEFAULT_PLAGUE_ID)
    fallback.setdefault("disease", source.get("disease", get_plague(DEFAULT_PLAGUE_ID)["name"]))
    fallback.setdefault("plague_tagline", get_plague(DEFAULT_PLAGUE_ID)["tagline"])
    fallback.setdefault("plague_abilities", list(get_plague(DEFAULT_PLAGUE_ID)["abilities"]))
    fallback.setdefault("plague_traits", dict(get_plague(DEFAULT_PLAGUE_ID)["traits"]))
    return fallback
