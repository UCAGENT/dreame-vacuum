"""Offline profile checks. Run with Python 3.12+ from the repository root."""

import base64
import gzip
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

# Load the pure Python profile code without starting Home Assistant or the cloud client.
package = ModuleType("profile_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/dreame_vacuum/dreame")]
sys.modules[package.__name__] = package
from profile_test import const
from profile_test.types import DreameVacuumDeviceCapability


class Aqua20Test(unittest.TestCase):
    def test_only_new_model_added(self):
        original = json.loads(gzip.decompress(base64.b64decode(const.DEVICE_INFO)))
        expected = original[3].setdefault("r500ea", original[3]["r500da"])
        self.assertEqual(original[0][expected][0], 0)  # Dreame
        self.assertEqual(const.load_device_info(), original)

    def test_native_profile_wins(self):
        fixture = [[], [], [], {"r500da": 3, "r500ea": 0}]
        packed = base64.b64encode(gzip.compress(json.dumps(fixture).encode()))
        with patch.object(const, "DEVICE_INFO", packed):
            self.assertEqual(const.load_device_info(), fixture)

    def test_runtime_load(self):
        for model, version in (("r500ea", 1938), ("r500da", 1971), ("unknown", 1)):
            with self.subTest(model=model):
                device = SimpleNamespace(
                    info=SimpleNamespace(model=f"dreame.vacuum.{model}", version=version),
                    get_property=lambda prop: None,
                    status=SimpleNamespace(current_segments={}, current_map=None, fill_light=None),
                    _map_manager=None,
                )
                capability = DreameVacuumDeviceCapability(device)
                if model == "unknown":
                    with self.assertRaisesRegex(Exception, "Unsupported Device"):
                        capability.load(const.load_device_info())
                else:
                    capability.load(const.load_device_info())
                    self.assertTrue(capability.loaded)
                    self.assertTrue(capability.map_v2)
                    self.assertEqual(device.info.model, f"dreame.vacuum.{model}")


if __name__ == "__main__":
    unittest.main()
