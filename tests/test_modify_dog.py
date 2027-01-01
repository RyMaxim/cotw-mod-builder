import sys
import types
import unittest


class _GuiStub:
  def __init__(self, *args, **kwargs):
    pass


gui_module = types.ModuleType("FreeSimpleGUI")
gui_module.__getattr__ = lambda _name: _GuiStub
sys.modules.setdefault("FreeSimpleGUI", gui_module)

from modbuilder.plugins import modify_dog


class ModifyDogTests(unittest.TestCase):
  def test_plugin_is_enabled_and_keeps_legacy_option_key(self) -> None:
    self.assertFalse(modify_dog.DEBUG)
    self.assertEqual(modify_dog.FILE, "editor/entities/hp_characters/dogs/dog_stats.dogstatstunec")
    self.assertEqual(modify_dog.OPTIONS[0]["name"], "Dog XP Multiplier")

  def test_default_multiplier_changes_nothing(self) -> None:
    self.assertEqual(modify_dog.update_values_at_offset({"dog_xp_multiplier": 1}), [])

  def test_multiplier_scales_level_thresholds_and_passive_xp(self) -> None:
    updates = {u["offset"]: u["value"] for u in modify_dog.update_values_at_offset({"dog_xp_multiplier": 5})}
    self.assertEqual(updates, {
      modify_dog.COMPANION_LEVEL_SCALE: 0.2,
      modify_dog.JOB_LEVEL_SCALE: 0.2,
      modify_dog.PASSIVE_XP_SCALE: 5.0,
    })
    self.assertEqual(modify_dog.format_options({"dog_xp_multiplier": 5}), "Modify Dog (5x XP)")


if __name__ == "__main__":
  unittest.main()
