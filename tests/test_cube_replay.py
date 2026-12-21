import itertools
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from cube_model import FACES, SOLVED, apply_moves, is_solved, replay, turn
import cube_robot as robot


class CubeReplayTests(unittest.TestCase):
    def test_facelet_order_and_inverse_turns(self):
        self.assertEqual(turn(SOLVED, "U", 1),
                         "UUUUUUUUUBBBRRRRRRRRRFFFFFFDDDDDDDDDFFFLLLLLLLLLBBBBBB")
        marked = "".join(chr(65 + i) for i in range(54))
        for face in FACES:
            for whole in (True, False):
                state = turn(marked, face, 1, whole)
                self.assertEqual(turn(state, face, 3, whole), marked)

    def test_commands_reproduce_the_requested_turns(self):
        moves = [face + count for face in FACES for count in "123"]
        for size in (1, 2, 3):
            for sequence in itertools.product(moves, repeat=size):
                if any(a[0] == b[0] for a, b in zip(sequence, sequence[1:])):
                    continue
                grips, _ = robot.motion._SolutionTransAndOptimize(list(sequence))
                groups = robot.motion.youhua1(robot.motion.jixie1(grips))
                actual, _ = replay(SOLVED, robot.motion.jixie2(groups))
                self.assertEqual(actual, list(sequence))

    def test_wrist_reset_and_grip_checks(self):
        _, frames = replay(SOLVED, [("LH", "open"), ("LW", "fast", 90), ("LH", "close")])
        self.assertEqual(frames, [SOLVED] * 4)
        with self.assertRaises(ValueError):
            replay(SOLVED, [("LH", "open"), ("RH", "open")])
        with self.assertRaises(ValueError):
            replay(SOLVED, [("RH", "open")])

    def test_solved_input_skips_solver_and_motion(self):
        with patch.object(robot, "solve", side_effect=AssertionError("unexpected solve")):
            result, frames = robot.plan(SOLVED)
        self.assertEqual(frames, [SOLVED])
        self.assertEqual(result["commands"], [])
        self.assertTrue(result["solved"])
        self.assertFalse(result["hardware_motion"])

    def test_fake_solution_cannot_report_success(self):
        with patch.object(robot, "solve", return_value=["F1"]):
            with self.assertRaises(RuntimeError):
                robot.plan(turn(SOLVED, "R", 1))

    def test_swappable_opposite_faces(self):
        state = apply_moves(SOLVED, ["U1", "D1"])
        with patch.object(robot, "solve", return_value=["U3", "D3"]):
            result, states = robot.plan(state)
        self.assertTrue(is_solved(states[-1]))
        self.assertEqual(len(states), 1 + result["command_count"])
        self.assertEqual(apply_moves(state, robot.parse_sequence(result["solution"])), SOLVED)

    def test_input_validation(self):
        self.assertEqual(robot.parse_sequence("R U’ F2 D3"), ["R1", "U3", "F2", "D3"])
        for bad in ("", "R0", "R2'", "R U X", "R " * 201):
            with self.assertRaises(ValueError):
                robot.parse_sequence(bad)
        for bad in (SOLVED[:-1], "U" * 54, SOLVED[::-1]):
            with self.assertRaises(ValueError):
                robot.validate(bad)

    def test_cli_solved_without_site_packages(self):
        data = subprocess.check_output([sys.executable, "-I", "-S", "-B", "-X", "utf8",
                                        str(ROOT / "tools" / "cube_robot.py"),
                                        "--scramble", "R R'", "--json"])
        self.assertEqual(json.loads(data)["turn_count"], 0)
