import tempfile
import unittest
from pathlib import Path

import yaml

from pylarexx.datalogger.Logger import TLX00
from pylarexx.datalogger.Sensor import ArexxSensorDetector


class CalibrationTest(unittest.TestCase):
    def load_logger(self, config):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sensors.yml"
            path.write_text(yaml.safe_dump(config))
            return TLX00({"conffile": path})

    def test_example_calibrates_each_channel_separately(self):
        # IDs and calibration offsets from example_pylarexx.yml.
        logger = self.load_logger({
            "sensors": [{"id": 17208, "name": "Living room"}],
            "calibration": [
                {"id": 17208, "values": {0: 1.56}},
                {"id": 17209, "values": {0: -8.43, 1: 0.0}},
            ],
            "config": {"DetectUnknownSensors": False},
        })
        detector = ArexxSensorDetector()
        for channel, offset in [(17208, 1.56), (17209, -8.43)]:
            with self.subTest(channel=channel):
                sensor = logger.sensors.get(str(channel)) or logger.detectSensor(str(channel))
                self.assertTrue(sensor)
                self.assertEqual(sensor.displayid, 17208)
                self.assertEqual(sensor.name, "Living room")
                baseline = detector.detectDevice(channel).rawToCooked(1000)
                self.assertAlmostEqual(sensor.rawToCooked(1000), baseline + offset)

    def test_explicit_type_retains_calibration_on_detection(self):
        logger = self.load_logger({
            "sensors": [{"id": 17208, "name": "Room", "type": "TSN-TH70E"}],
            "calibration": [{"id": 17209, "values": {0: -1.25}}],
        })
        self.assertEqual(logger.detectSensor("17208").calibrationValues, {})
        self.assertEqual(logger.detectSensor("17209").calibrationValues, {0: -1.25})

    def test_unconfigured_device_is_not_calibrated(self):
        with self.assertLogs(level="ERROR") as logs:
            logger = self.load_logger({
                "sensors": [{"id": 17208, "name": "Room"}],
                "calibration": [{"id": 18139, "values": {0: 2}}],
            })
        self.assertIn("18139", " ".join(logs.output))
        self.assertNotIn("18139", logger.sensors)
        self.assertEqual(logger.detectSensor("18139").calibrationValues, {})
