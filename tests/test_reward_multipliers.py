import unittest

from modbuilder import mods2
from modbuilder.plugins import increase_cash_reward, increase_xp_reward


class RewardMultiplierTests(unittest.TestCase):
  def test_labels_preserve_fractional_multipliers(self):
    self.assertEqual(increase_cash_reward.format_options({"cash_reward_multiplier": 0.5}),
                     "Increase Cash Reward (0.5x)")
    self.assertEqual(increase_xp_reward.format_options({"xp_reward_multiplier": 2.2, "weapon_score_multiplier": 3.7}),
                     "Increase XP Reward (2.2x XP, 3.7x weapon score)")
    self.assertEqual(increase_xp_reward.format_options({"xp_reward_multiplier": 0.5}),
                     "Increase XP Reward (0.5x XP, 0.5x weapon score)")
    self.assertEqual(increase_cash_reward.format_options({"cash_reward_multiplier": 2.0}),
                     "Increase Cash Reward (2x)")

  def assert_reward_cells(self, plugin, options, expected):
    adf = mods2.deserialize_adf(plugin.FILE, modded=False)
    updates = plugin.update_values_at_coordinates(options)
    seen = []
    for update in updates:
      sheet, coordinates = update["sheet"], update["coordinates"]
      with self.subTest(plugin=plugin.NAME, sheet=sheet, coordinates=coordinates):
        cell = mods2.XlsxCell(plugin.FILE, adf, update)
        label = mods2.XlsxCell(plugin.FILE, adf, {
          "sheet": sheet, "coordinates": f"A{int(coordinates[1:])}",
        }).value
        column = coordinates[0]
        self.assertEqual(cell.data_type, 2, f"{sheet}!{coordinates} is not a numeric reward")
        self.assertEqual(update["transform"], "multiply")
        key = (sheet, label.decode("utf-8"), column)
        self.assertIn(key, expected, f"Unexpected reward at {sheet}!{coordinates}: {label!r}")
        self.assertEqual(update["value"], expected[key])
        seen.append(key)
    self.assertCountEqual(seen, expected.keys())

  def test_xp_reward_coordinates_match_expected_rewards(self):
    xp, weapon = 2.2, 3.7
    expected = {
      ("harvest_reward_globals", "Base XP", "B"): xp,
      ("harvest_reward_globals", "XP Span", "B"): xp,
      ("harvest_reward_globals", "Base Weapon Score", "B"): weapon,
      ("harvest_reward_globals", "Weapon Score Span", "B"): weapon,
    }
    for name in (
      "reward_mission_cash_small", "reward_mission_cash_medium", "reward_mission_cash_large",
      "reward_poi_unlocked", "reward_shed_collected", "reward_artifact_collected",
      "reward_mission_sm8645", "reward_mission_mm10310", "reward_mission_mm20130_pop_haggis_cash_medium",
      "reward_mission_nb23220_milestone", "reward_mission_nb23240_milestone",
      "reward_mission_nb23340_milestone", "reward_mission_sm23350_milestone",
      "reward_achievement_small", "reward_achievement_medium", "reward_achievement_large",
    ):
      expected[("custom_rewards", name, "C")] = xp
    self.assert_reward_cells(increase_xp_reward, {"xp_reward_multiplier": xp, "weapon_score_multiplier": weapon}, expected)

  def test_cash_reward_coordinates_match_expected_rewards(self):
    cash = 0.5
    expected = {
      ("harvest_reward_globals", "Base Cash", "B"): cash,
      ("harvest_reward_globals", "Cash Span", "B"): cash,
    }
    for name in (
      "reward_mission_cash_small", "reward_mission_cash_medium", "reward_mission_cash_large",
      "reward_mission_sm8645", "reward_mission_mm10310", "reward_mission_mm20130_pop_haggis_cash_medium",
      "reward_competition_bronze", "reward_competition_silver", "reward_competition_gold",
      "reward_halloween_200", "reward_halloween_500", "reward_halloween_1000",
    ):
      expected[("custom_rewards", name, "B")] = cash
    self.assert_reward_cells(increase_cash_reward, {"cash_reward_multiplier": cash}, expected)

  def test_nonzero_custom_rewards_are_covered_by_each_plugin(self):
    for plugin, column, options in (
      (increase_xp_reward, "C", {"xp_reward_multiplier": 2.0, "weapon_score_multiplier": 3.0}),
      (increase_cash_reward, "B", {"cash_reward_multiplier": 2.0}),
    ):
      with self.subTest(plugin=plugin.NAME):
        adf = mods2.deserialize_adf(plugin.FILE, modded=False)
        sheet, _ = mods2.get_sheet(adf, "custom_rewards")
        updates = {update["coordinates"] for update in plugin.update_values_at_coordinates(options)
                   if update["sheet"] == "custom_rewards"}
        missing = []
        for row in range(1, sheet["Rows"].value + 1):
          name = mods2.XlsxCell(plugin.FILE, adf, {"sheet": "custom_rewards", "coordinates": f"A{row}"}).value
          if not isinstance(name, bytes) or not name.startswith(b"reward_"):
            continue
          coordinate = f"{column}{row}"
          cell = mods2.XlsxCell(plugin.FILE, adf, {"sheet": "custom_rewards", "coordinates": coordinate})
          if cell.data_type == 2 and cell.value != 0 and coordinate not in updates:
            missing.append(f"{coordinate}: {name.decode('utf-8')}")
        self.assertFalse(missing, f"{plugin.NAME} is missing nonzero rewards:\n  " + "\n  ".join(missing))


if __name__ == "__main__":
  unittest.main()
