"""Run a simultaneous two-lane duel. Each model sees only public state."""

import json
import random
import argparse
import time
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:11434/api/generate"
ROLES = {
    "Rush": "Attack relentlessly. Stack force on a weak lane and finish damaged gates.",
    "Counter": "Defend threatened gates efficiently, bank energy, then counterattack where exposed.",
}
MOVES = {"bank": (0, 0), "scout": (1, 2), "line": (3, 5), "ram": (5, 9)}
RULES = """Win by destroying either enemy gate or having more total gate HP after 10 turns.
Both sides act simultaneously. Each turn gain 2 energy up to 6 (already included).
Choose one reinforcement on L or R, or bank. Scout costs 1 adds 2 force,
line costs 3 adds 5, ram costs 5 adds 9. On each lane forces cancel 1:1.
Surviving force deals up to 4 damage to the opposing gate, spending that much
force. Excess force persists. Each pair of numbers is [L,R]. Choose one legal action."""


def choices(energy):
    return ["bank"] + [
        name + lane
        for name, (cost, _) in MOVES.items()
        if cost and cost <= energy
        for lane in "LR"
    ]


def offline(role, state, seed):
    """Select a legal move without a model server."""
    own, other = state["you"], state["enemy"]
    rng = random.Random(seed)
    lane = rng.choice([0, 1])
    if role == "Rush":
        if other["hp"][0] != other["hp"][1]:
            lane = other["hp"].index(min(other["hp"]))
    else:
        if own["hp"][0] != own["hp"][1]:
            lane = own["hp"].index(min(own["hp"]))
        if own["energy"] < 5 and min(own["hp"]) >= 10:
            return "bank"
    move = max(
        (name for name, (cost, _) in MOVES.items() if cost <= own["energy"]),
        key=lambda name: MOVES[name][1],
    )
    return move + "LR"[lane] if move != "bank" else move


def decide(role, state, seed, model=None):
    if not model:
        return offline(role, state, seed)
    legal = choices(state["you"]["energy"])
    request = dict(
        model=model,
        stream=False,
        keep_alive="5m",
        system=ROLES[role] + " " + RULES,
        prompt=json.dumps(state) + " Legal moves " + str(legal),
        format={
            "type": "object",
            "properties": {"move": {"type": "string", "enum": legal}},
            "required": ["move"],
        },
        options=dict(num_ctx=2048, num_predict=40, temperature=0.55, seed=seed),
    )
    call = urllib.request.Request(
        URL, json.dumps(request).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(call, timeout=150) as reply:
        move = json.loads(json.load(reply)["response"])["move"]
    if move not in legal:
        raise ValueError(move)
    return move


def resolve(players, moves):
    for p, move in zip(players, moves, strict=True):
        if move not in choices(p["energy"]):
            raise ValueError("Invalid or unaffordable move")
        if move != "bank":
            cost, power = MOVES[move[:-1]]
            p["energy"] -= cost
            p["force"]["LR".index(move[-1])] += power
    for lane in range(2):
        clash = min(p["force"][lane] for p in players)
        for i, p in enumerate(players):
            p["force"][lane] -= clash
            damage = min(4, p["force"][lane], players[1 - i]["hp"][lane])
            players[1 - i]["hp"][lane] -= damage
            p["force"][lane] -= damage


def initial():
    return [dict(hp=[14, 14], force=[0, 0], energy=2) for _ in ROLES]


def play(log, seed, model=None):
    players = initial()

    def record(**event):
        print(json.dumps(event), file=log, flush=True)

    record(model=model or "offline", roles=ROLES, seed=seed, initial=players)
    for turn in range(1, 11):
        for p in players:
            p["energy"] = min(6, p["energy"] + 2)
        moves = [
            decide(
                role,
                dict(turn=turn, you=players[i], enemy=players[1 - i]),
                seed + 2 * turn + i,
                model,
            )
            for i, role in enumerate(ROLES)
        ]
        resolve(players, moves)
        record(turn=turn, moves=moves, after=players)
        print(
            turn,
            *[
                f"{role} {move} {p['hp']}"
                for role, move, p in zip(ROLES, moves, players)
            ],
            flush=True,
        )
        if any(0 in p["hp"] for p in players):
            break
    scores = [(0 not in p["hp"], sum(p["hp"])) for p in players]
    result = (
        "Draw" if scores[0] == scores[1] else list(ROLES)[scores.index(max(scores))]
    )
    record(result=result)
    print("Result", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, help="Use a repeatable random seed")
    parser.add_argument(
        "--model", help="Use an installed local Ollama model for both sides"
    )
    parser.add_argument("--output", type=Path, help="New JSON Lines replay file")
    args = parser.parse_args()
    seed = args.seed if args.seed is not None else random.randrange(1000000)
    path = args.output or Path(time.strftime("match-%Y%m%d-%H%M%S.jsonl"))
    try:
        with path.open("x", encoding="utf-8") as log:
            print(path, flush=True)
            play(log, seed, args.model)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
