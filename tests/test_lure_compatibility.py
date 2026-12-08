import importlib
import json
import shutil
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from deca.hashes import hash32_func
from modbuilder import mods


INTEREST_FILE = "settings/hp_settings/animal_interest.bin"
LOOKUP_FILE = "settings/hp_settings/animal_interest.json"
RANGE_HASH = 0x7C01072C

# This entry is explicitly marked null in the lookup and is not a supported lure.
IGNORED_HASHES = {1348490002}


def lookup_problems(nodes, names):
  """Describe every current game entry requiring a lookup or parser update."""
  problems = []
  for node in nodes:
    key = str(node.name_hash)
    if key not in names:
      problems.append(f"{key}: missing from {LOOKUP_FILE}")
      continue
    name = names[key]
    if name is None and node.name_hash in IGNORED_HASHES:
      continue
    if not isinstance(name, str) or not name:
      problems.append(f"{key}: expected an equipment name, got {name!r}")
      continue
    if hash32_func(name) != node.name_hash:
      problems.append(f"{key}: {name!r} hashes to {hash32_func(name)}")
    if RANGE_HASH not in node.prop_map:
      problems.append(f"{key}: {name!r} has no lure range property")
  return problems


class LureCompatibilityTests(unittest.TestCase):
  def setUp(self):
    self.root = mods.open_rtpc(mods.get_org_file(INTEREST_FILE))
    with (mods.LOOKUP_PATH / LOOKUP_FILE).open(encoding="utf-8") as file:
      self.names = json.load(file)["equipment_name_hash"]

  def test_game_lure_entries_have_valid_lookup_names_and_ranges(self):
    self.assertTrue(self.root.child_table, f"No lure entries found in {INTEREST_FILE}")
    problems = lookup_problems(self.root.child_table, self.names)
    self.assertFalse(problems, "Update lure lookup or parser:\n  " + "\n  ".join(problems))

  def test_lookup_diagnostics_distinguish_missing_invalid_and_ignored_entries(self):
    nodes = [SimpleNamespace(name_hash=value, prop_map={}) for value in (1, 2, 3, 1348490002)]
    problems = lookup_problems(nodes, {"2": "wrong_name", "3": None, "1348490002": None})
    self.assertTrue(any("1: missing" in problem for problem in problems))
    self.assertTrue(any("2: 'wrong_name' hashes to" in problem for problem in problems))
    self.assertTrue(any("2: 'wrong_name' has no lure range" in problem for problem in problems))
    self.assertTrue(any("3: expected an equipment name" in problem for problem in problems))
    self.assertFalse(any("1348490002" in problem for problem in problems))

  def test_all_nonempty_lookup_names_match_their_hashes(self):
    problems = []
    for key, name in self.names.items():
      if not key.isdecimal():
        problems.append(f"{key!r}: key is not a decimal hash")
      elif name is not None and (not isinstance(name, str) or not name):
        problems.append(f"{key}: expected a name or null, got {name!r}")
      elif name is not None and hash32_func(name) != int(key):
        problems.append(f"{key}: {name!r} hashes to {hash32_func(name)}")
    self.assertFalse(problems, f"Invalid entries in {LOOKUP_FILE}:\n  " + "\n  ".join(problems))

  def test_every_supported_lure_range_is_updated(self):
    problems = lookup_problems(self.root.child_table, self.names)
    if problems:
      self.skipTest("Fix the lure lookup compatibility failures first")
    lures = importlib.import_module("modbuilder.plugins.modify_lures")
    values = {
      "remote_caller": 701.0,
      "handheld_caller": 702.0,
      "scent": 703.0,
      "decoy": 704.0,
      "feeder_bait": 705.0,
    }
    options = {f"{category}_range": value for category, value in values.items()}
    options["feeder_range"] = options.pop("feeder_bait_range")
    expected = bytearray(mods.get_org_file(INTEREST_FILE).read_bytes())
    self.assertTrue(lures.ALL_LURES)
    self.assertEqual(
      {lure.name_hash for lure in lures.ALL_LURES},
      {node.name_hash for node in self.root.child_table if self.names[str(node.name_hash)] is not None},
    )
    for lure in lures.ALL_LURES:
      prop = next(node for node in self.root.child_table if node.name_hash == lure.name_hash).prop_map[RANGE_HASH]
      struct.pack_into("f", expected, prop.data_pos, values[lure.type])

    original_mod_path = mods.MOD_PATH
    with tempfile.TemporaryDirectory() as temp_dir:
      try:
        mods.MOD_PATH = Path(temp_dir)
        destination = mods.get_modded_file(INTEREST_FILE)
        destination.parent.mkdir(parents=True)
        shutil.copy2(mods.get_org_file(INTEREST_FILE), destination)
        lures.process(options)
        self.assertEqual(destination.read_bytes(), expected)
        self.assertIsNotNone(mods.open_rtpc(destination))
      finally:
        mods.MOD_PATH = original_mod_path


if __name__ == "__main__":
  unittest.main()
