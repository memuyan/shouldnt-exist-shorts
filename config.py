"""
Central config for Shouldn't Exist daily Shorts automation.
"""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

# Shouldn't Exist channel voice: mysterious, documentary-like, each video
# reveals one real-but-impossible thing in deep sea biology, lost history,
# extreme physics, strange microbiology, or cosmology.
TOPICS = [
    {
        "niche": "deep_sea_impossible",
        "prompt_hint": (
            "one surprising, verifiable fact about a specific deep-sea or "
            "marine creature that shouldn't exist by common biological "
            "intuition. Name the exact species (glass octopus, immortal "
            "jellyfish, Pompeii worm, etc.). Explain the specific trick that "
            "makes it work. Avoid generic 'the ocean is mysterious' lines."
        ),
        "visual_keywords": [
            "glass octopus deep sea bioluminescence",
            "immortal jellyfish turritopsis underwater",
            "pitch black deep ocean particles blue",
            "bioluminescent creature abyss",
            "deep sea hydrothermal vent",
        ],
        "hashtags": "#shouldntexist #deepseafacts #biology #science #shorts",
    },
    {
        "niche": "biology_mind_bending",
        "prompt_hint": (
            "one surprising, verifiable fact about an organism with a "
            "mechanism that defies expectation: parasitic mind control, "
            "regenerating tissue, extreme survival, impossible symbiosis. "
            "Name the specific species and the specific mechanism."
        ),
        "visual_keywords": [
            "cordyceps fungus ant jungle macro",
            "tardigrade extreme survival microscope",
            "parasitic wasp caterpillar",
            "axolotl regeneration pink",
            "rainforest macro mysterious",
        ],
        "hashtags": "#shouldntexist #biology #parasites #science #shorts",
    },
    {
        "niche": "lost_history",
        "prompt_hint": (
            "one surprising, verifiable fact about a lost or mysterious "
            "piece of ancient history, archaeology, or a strange real event "
            "most people have never heard of. Name the place, year, and "
            "specific artifact or incident."
        ),
        "visual_keywords": [
            "ancient ruins mysterious torchlight",
            "egyptian hieroglyphs dark",
            "dark forest archaeology dig",
            "nazca lines peru aerial",
            "ancient scroll parchment candle",
        ],
        "hashtags": "#shouldntexist #history #mystery #archaeology #shorts",
    },
    {
        "niche": "extreme_physics",
        "prompt_hint": (
            "one surprising, verifiable fact about a physical phenomenon "
            "that violates intuition: quantum weirdness, extreme states of "
            "matter, bizarre astrophysical objects, geological impossibilities. "
            "Be specific: name the effect and give a concrete example."
        ),
        "visual_keywords": [
            "black hole accretion disk dark space",
            "supernova explosion nebula",
            "quantum particles blue energy abstract",
            "lightning storm dark sky",
            "magnetar neutron star cosmic",
        ],
        "hashtags": "#shouldntexist #physics #space #science #shorts",
    },
    {
        "niche": "weird_microbiology",
        "prompt_hint": (
            "one surprising, verifiable fact about microbes, viruses, or "
            "single-celled life with capabilities that break intuition. "
            "Name the organism and the specific ability."
        ),
        "visual_keywords": [
            "virus bacteriophage microscope",
            "slime mold pulsating fluorescent",
            "extremophile bacteria colorful",
            "microscope lab glow blue",
            "bacteria culture petri dish macro",
        ],
        "hashtags": "#shouldntexist #microbiology #science #facts #shorts",
    },
]


VIDEOS_PER_DAY = 1

# One Short per window. Times are UTC. Default: 17:00 UTC = 19:00 Israel / 12:00 ET.
POST_WINDOWS = (
    {"name": "primary", "utc_hour": 17},
)
SLOT_NAMES = {w["name"]: i for i, w in enumerate(POST_WINDOWS)}


def slot_for_now(name: str | None = None) -> int:
    if name:
        key = name.strip().lower()
        if key.isdigit():
            return max(0, min(VIDEOS_PER_DAY - 1, int(key)))
        if key in SLOT_NAMES:
            return SLOT_NAMES[key]
    return 0


def pick_topic_for_slot(slot: int = 0):
    import datetime
    day_index = datetime.date.today().timetuple().tm_yday
    return TOPICS[(day_index + int(slot)) % len(TOPICS)]


def pick_topic_for_today():
    return pick_topic_for_slot(slot_for_now())


# ---- Video settings ----
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
TARGET_DURATION_SECONDS = 45
MIN_DURATION_SECONDS = 38
MAX_DURATION_SECONDS = 58
END_CTA = "Follow for more things that shouldn't exist."
FONT_SIZE = 70
CAPTION_COLOR = "white"
CAPTION_HIGHLIGHT_COLOR = "#FFD700"

# edge-tts voice - a mysterious male narrator (same vibe as Shouldn't Exist)
TTS_VOICE = "en-US-GuyNeural"

# Output paths
WORKDIR = "workdir"
