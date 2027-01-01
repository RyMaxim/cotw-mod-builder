from typing import List

DEBUG = False
NAME = "Modify Dog"
DESCRIPTION = "Make your dog level up faster. Divides the XP needed for each companion level and job level, and multiplies passive XP."
# Patch 9.4 removed settings/hp_settings/dog_stats.bin. Dog XP now lives in this DogStatsTuning ADF file.
FILE = "editor/entities/hp_characters/dogs/dog_stats.dogstatstunec"
OPTIONS = [
  { "name": "Dog XP Multiplier", "min": 1, "max": 10, "default": 1, "initial": 1, "increment": 1,
    "note": "5 = your dog levels up about 5 times faster" },
]

# Offsets of the DogFormula.Scale floats in dog_stats.dogstatstunec (game version 3398041)
COMPANION_LEVEL_SCALE = 168  # XpStats.CompanionXp.TotalXPForLevel.Scale
PASSIVE_XP_SCALE = 192       # XpStats.CompanionXp.PassiveXP.Scale
JOB_LEVEL_SCALE = 220        # XpStats.JobXp.TotalXPForLevel.Scale

def format_options(options: dict) -> str:
  xp = int(options["dog_xp_multiplier"])
  return f"Modify Dog ({xp}x XP)"

def update_values_at_offset(options: dict) -> List[dict]:
  xp = float(int(options["dog_xp_multiplier"]))
  if xp <= 1:
    return []
  return [
    { "offset": COMPANION_LEVEL_SCALE, "value": 1.0 / xp },
    { "offset": JOB_LEVEL_SCALE, "value": 1.0 / xp },
    { "offset": PASSIVE_XP_SCALE, "value": xp },
  ]
