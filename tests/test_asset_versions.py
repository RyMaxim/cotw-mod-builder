import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml
from packaging.version import Version

from modbuilder import assets
from scripts import write_asset_versions


class AssetVersionTests(unittest.TestCase):
  def test_name_map_preserves_quoted_and_legacy_unquoted_versions(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      path = Path(temp_dir) / "name_map.yaml"
      for value, expected in (("2.10", "2.10"), ('"2.10"', "2.10"), ("2.1", "2.1"), ("2.10.0", "2.10.0")):
        with self.subTest(value=value):
          path.write_text(f"version: {value}\n", encoding="utf-8")
          self.assertEqual(assets._read_name_map_yaml_version(path), expected)
          with patch.object(assets, "get_name_map_file", return_value=path):
            self.assertEqual(assets.read_name_map_version(), expected)

  def test_unquoted_two_ten_is_compatible_but_two_one_is_not(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      path = Path(temp_dir) / "name_map.yaml"
      path.write_text("version: 2.10\n", encoding="utf-8")
      self.assertEqual(assets._validate_name_map_version(path, "2.10"), ([], "2.10"))
      path.write_text("version: 2.1\n", encoding="utf-8")
      warnings, found = assets._validate_name_map_version(path, "2.10")
      self.assertEqual(found, "2.1")
      self.assertTrue(warnings)

  def test_build_writer_quotes_version_and_preserves_other_yaml(self):
    with tempfile.TemporaryDirectory() as temp_dir:
      root = Path(temp_dir)
      path = root / "modbuilder" / "name_map.yaml"
      path.parent.mkdir()
      path.write_text("# comment\nversion: 2.9\nitems:\n  item: value\n", encoding="utf-8")
      write_asset_versions.update_name_map_version(root, "2.10")
      contents = path.read_text(encoding="utf-8")
      self.assertEqual(contents, '# comment\nversion: "2.10"\nitems:\n  item: value\n')
      self.assertEqual(yaml.safe_load(contents)["version"], "2.10")
      self.assertEqual(assets._validate_name_map_version(path, assets.normalize_bundle_version(Version("2.10.3"))), ([], "2.10"))


if __name__ == "__main__":
  unittest.main()
