"""Exercise the offline calibration entry point without OpenCV or a display."""

import os
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "calibration" / "point.py"


class PointCalibrationTest(unittest.TestCase):
    def setUp(self):
        self.cv2 = Mock(EVENT_LBUTTONDOWN=1)
        self.cv2.imread.return_value = {(index, index): (1, 2, 3)
                                        for index in range(1, 11)}
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(directory.name)
        self.points_file = Path("points.txt")

    def run_tool(self):
        with patch.dict(sys.modules, cv2=self.cv2):
            runpy.run_path(str(SCRIPT), run_name="__main__")

    def click(self, index):
        callback = self.cv2.setMouseCallback.call_args[0][1]
        callback(self.cv2.EVENT_LBUTTONDOWN, index, index, 0, None)

    def test_ninth_click_saves_once_and_exits_without_reopening_window(self):
        def pump_events(_):
            call = self.cv2.waitKey.call_count
            if call > 9:
                self.fail("calibration returned to the preview after its ninth point")
            self.click(call)
            if call == 9:
                # The same GUI event pump can deliver more than one click.
                self.click(10)
            return -1

        self.cv2.waitKey.side_effect = pump_events
        self.run_tool()

        self.assertEqual(self.cv2.imshow.call_count, 9)
        self.assertEqual(self.cv2.circle.call_count, 9)
        self.cv2.destroyAllWindows.assert_called_once_with()
        self.assertEqual(self.points_file.read_text().splitlines(), [
            "block_r{0} = exchange(({0}, {0}))".format(index)
            for index in range(1, 10)
        ])

    def test_quit_before_ninth_point_does_not_overwrite_existing_output(self):
        self.points_file.write_text("previous calibration")
        self.cv2.waitKey.return_value = ord("q")

        self.run_tool()

        self.cv2.destroyAllWindows.assert_called_once_with()
        self.assertEqual(self.points_file.read_text(), "previous calibration")

    def test_missing_or_unreadable_image_exits_before_opening_gui(self):
        self.cv2.imread.return_value = None
        self.cv2.waitKey.side_effect = AssertionError(
            "attempted GUI event processing for an unreadable image")
        with self.assertRaisesRegex(SystemExit, "44[.]jpg"):
            self.run_tool()
        self.cv2.namedWindow.assert_not_called()
        self.assertFalse(self.points_file.exists())


if __name__ == "__main__":
    unittest.main()
