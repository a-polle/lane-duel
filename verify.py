"""Replay a log and check every move, intermediate state and final result."""

import argparse
import json
from pathlib import Path
from duel import initial, resolve


def verify(log):
    header, *turns, end = map(json.loads, log)
    players = initial()
    if header["initial"] != players or not 1 <= len(turns) <= 10:
        raise ValueError("Invalid starting state or turn count")
    for index, turn in enumerate(turns, 1):
        if turn["turn"] != index or any(0 in p["hp"] for p in players):
            raise ValueError(f"Unexpected turn {index}")
        for player in players:
            player["energy"] = min(6, player["energy"] + 2)
        resolve(players, turn["moves"])
        if players != turn["after"]:
            raise ValueError(f"Incorrect state on turn {index}")
    a, b = [p["hp"] for p in players]
    if len(turns) != 10 and min(a + b) != 0:
        raise ValueError("Match ended early")
    delta = sum(a) - sum(b)
    if (0 in a) != (0 in b):
        delta = -1 if 0 in a else 1
    result = "Rush" if delta > 0 else "Counter" if delta < 0 else "Draw"
    if end["result"] != result:
        raise ValueError("Incorrect result")
    return len(turns), result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        with args.log.open(encoding="utf-8") as match:
            count, winner = verify(match)
        print("Verified", count, "turns", winner)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
