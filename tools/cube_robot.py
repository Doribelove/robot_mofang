"""将三阶魔方打乱或读入 54 个面贴，求解并回放双臂动作。"""

import argparse
from contextlib import redirect_stdout
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cube_model import FACES, SOLVED, apply_moves, is_solved, replay
from trace_moves import motion, parse_move

DEMO = "R U2 F' L D2 B R' U"
SOLVER = Path(os.environ.get("KOCIEMBA_BIN", "/opt/kociemba/kociemba")).resolve()


def notation(moves):
    return " ".join(face + {"1": "", "2": "2", "3": "'"}[n] for face, n in moves)


def parse_sequence(text):
    tokens = text.replace("’", "'").split()
    if not 1 <= len(tokens) <= 200:
        raise ValueError("请输入 1 至 200 步，以空格分隔。")
    try:
        return [parse_move(token) for token in tokens]
    except argparse.ArgumentTypeError as exc:
        raise ValueError("转法格式有误，请使用 R U2 F' 这样的记号。") from exc


def validate(state):
    if len(state) != 54 or any(state.count(face) != 9 for face in FACES):
        raise ValueError("需要 54 个面贴，U R F D L B 各 9 个。")
    if state[4::9] != FACES:
        raise ValueError("每面按行读取，六个中心必须依次为 U R F D L B。")


def solve(state):
    # Use the independent command-line solver with its own read-only table cache.
    try:
        result = subprocess.run([str(SOLVER), state], cwd=SOLVER.parent,
                                capture_output=True, text=True, timeout=15)
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("求解器超时。") from exc
    except OSError as exc:
        raise RuntimeError("无法启动 Kociemba 命令行程序。") from exc
    if result.returncode == 2:
        raise ValueError("魔方状态不可复原，请检查棱块、角块和输入方向。")
    if result.returncode:
        raise RuntimeError("求解器运行失败。")
    return parse_sequence(result.stdout)


def plan(state):
    validate(state)
    moves, grips, commands, before = [], [], [], []
    if state != SOLVED:
        formula = solve(state)
        if apply_moves(state, formula) != SOLVED:
            raise RuntimeError("求解公式校验失败。")
        # jisuan prints internal candidate lists. Keep the CLI's JSON output clean.
        with redirect_stdout(None):
            moves = motion.jisuan(0, formula)
        grips, _ = motion._SolutionTransAndOptimize(moves.copy())
        groups = motion.jixie1(grips)
        before = motion.jixie2(groups[:-1])  # Skip the lookahead sentinel.
        commands = motion.jixie2(motion.youhua1(groups))

    turns, frames = replay(state, commands)
    if turns != moves or not is_solved(frames[-1]):
        raise RuntimeError("双臂回放与复原公式不一致。")
    return {
        "facelets": state,
        "solution": notation(moves),
        "turn_count": len(moves),
        "grips": grips,
        "before_merge": len(before),
        "command_count": len(commands),
        "commands": commands,
        "final_facelets": frames[-1],
        "solved": True,
        "hardware_motion": False,
    }, frames


def net(state):
    sides = dict(zip(FACES, [state[i:i+9] for i in range(0, 54, 9)]))
    for strip in (" U  ", "LFRB", " D  "):
        for j in (0, 3, 6):
            yield "  ".join(" ".join(sides.get(face, " " * 9)[j:j+3]) for face in strip)


def print_text(report, steps):
    print("双臂魔方机器人  /  离线回放")
    print("打乱公式  " + report["scramble"] if report["scramble"] else "输入  54 个面贴")
    print("\n初始状态                       双臂回放结果")
    for a, b in zip(net(report["facelets"]), net(report["final_facelets"])):
        print((a + "     " + b).rstrip())
    print("\n复原公式  " + (report["solution"] or "已复原，无需转动"))
    print("转面 {turn_count} 步   指令合并 {before_merge} → {command_count} 条".format(**report))
    print("回放校验通过  ·  六面均已复原")
    if steps:
        print("\nLW / RW 左右腕    LH / RH 左右爪")
        for n, command in enumerate(report["commands"], 1):
            print("{:3d}  {}".format(n, "  ".join(map(str, command))))
    else:
        print("\n--steps 查看动作   --json 导出数据   --html 导出交互回放")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--scramble", metavar="MOVES", help='打乱公式，例如 "R U F2"')
    source.add_argument("--facelets", metavar="STATE", help="按 URFDLB 顺序输入 54 个面贴")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--steps", action="store_true", help="列出双腕和夹爪指令")
    output.add_argument("--json", action="store_true", help="输出 JSON 计划")
    output.add_argument("--html", action="store_true", help="输出独立 HTML 回放页面")
    args = parser.parse_args()
    try:
        scramble = None
        if args.facelets is None:
            turns = parse_sequence(DEMO if args.scramble is None else args.scramble)
            state = apply_moves(SOLVED, turns)
            scramble = notation(turns)
        else:
            state = "".join(args.facelets.split())
        report, frames = plan(state)
    except (ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    report["scramble"] = scramble
    if args.json:
        print(json.dumps(report))
    elif args.html:
        template = Path(__file__).with_name("cube_replay.html").read_text(encoding="utf-8")
        payload = json.dumps(dict(report, frames=frames)).replace("<", "\\u003c")
        print(template.replace("__PLAN__", payload))
    else:
        print_text(report, args.steps)


if __name__ == "__main__":
    main()
