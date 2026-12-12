"""Trace two cube turns in the given order, using the robot's motion tables."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import jixiecost as motion


def parse_move(token):
    suffix = {"": "1", "'": "3", "1": "1", "2": "2", "3": "3"}
    if not token or token[0] not in "URFDLB" or token[1:] not in suffix:
        raise argparse.ArgumentTypeError(
            "expected a face (U R F D L B) with an optional suffix, e.g. R, R2 or R'"
        )
    return token[0] + suffix[token[1:]]


def trace_pair(first, second):
    # The planner rewrites face names as the grippers reorient the cube.
    grips, _ = motion._SolutionTransAndOptimize([first, second])
    groups = motion.jixie1(grips)
    # youhua1 needs the lookahead sentinel. jixie2 only accepts real groups.
    return grips, groups[:-1], motion.youhua1(groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("moves", nargs=2, type=parse_move, metavar="MOVE")
    parser.add_argument("--before", action="store_true",
                        help="list commands before merging adjacent groups")
    args = parser.parse_args()
    grips, before, after = trace_pair(*args.moves)
    raw = motion.jixie2(before)
    merged = motion.jixie2(after)
    print("Grips:  " + " ".join(grips))
    print("Before: {}  ({})".format(" ".join(before), len(raw)))
    print("After:  {}  ({})".format(" ".join(after), len(merged)))
    print()
    print("Commands before merging" if args.before else "Commands after merging")
    for i, step in enumerate(raw if args.before else merged, 1):
        print("{:2d}  {}".format(i, " ".join(map(str, step))))


if __name__ == "__main__":
    main()
