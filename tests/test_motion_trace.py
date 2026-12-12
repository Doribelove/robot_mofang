import argparse
import itertools
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import trace_moves
import jixiecost as motion


class MotionTraceTest(unittest.TestCase):
    def test_move_notation(self):
        for token, expected in [("R", "R1"), ("F2", "F2"), ("U'", "U3"), ("L3", "L3")]:
            self.assertEqual(trace_moves.parse_move(token), expected)
        for token in ("", "R0", "r", "RU", "F2'", "Z1"):
            with self.assertRaises(argparse.ArgumentTypeError):
                trace_moves.parse_move(token)

    def test_ru_without_site_packages(self):
        command = [sys.executable, "-I", "-S", "-B",
                   str(ROOT / "tools" / "trace_moves.py"), "R", "U"]
        for flags, count in [([], 11), (["--before"], 20)]:
            with self.subTest(flags=flags):
                lines = subprocess.check_output(command + flags, text=True).splitlines()
                self.assertEqual(lines[:3], [
                    "Grips:  R1 r1",
                    "Before: tz5 zd3 fw1 tz6 zb3 fw3  (20)",
                    "After:  tz5 zd3 ft16 zb3  (11)",
                ])
                self.assertEqual(len(lines[5:]), count)

    def test_ru_reuses_left_wrist_and_omits_trailing_reset(self):
        _, _, after = trace_moves.trace_pair("R1", "U1")
        self.assertEqual(motion.jixie2(after)[7:], [
            ("RH", "open"), ("LW", "slow", -90), ("RH", "close"),
            ("RW", "Medium", -90),
        ])

    def test_rd_retains_the_intermediate_reset(self):
        _, before, after = trace_moves.trace_pair("R1", "D1")
        self.assertEqual(after, ["tz6", "zb3", "fw3", "zd3"])
        self.assertEqual(len(motion.jixie2(before)), 14)
        self.assertEqual(len(motion.jixie2(after)), 11)

    def test_distinct_face_pairs(self):
        for first, second in itertools.permutations("URFDLB", 2):
            for a, b in itertools.product("123", repeat=2):
                pair = (first + a, second + b)
                with self.subTest(pair=pair):
                    _, before, after = trace_moves.trace_pair(*pair)
                    steps = motion.jixie2(after)
                    self.assertEqual(len(steps), motion.quanjie(list(pair)))
                    self.assertLessEqual(len(steps), len(motion.jixie2(before)))
                    both = {"LH", "RH"}
                    closed = both.copy()
                    for part, action, *rest in steps:
                        if action == "open":
                            closed.remove(part)
                        elif action == "close":
                            closed.add(part)
                        elif action == "Medium":
                            self.assertEqual(closed, both)
                        self.assertTrue(closed)
                    self.assertEqual(closed, both)
