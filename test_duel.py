import contextlib
import io
import unittest
from unittest.mock import patch

import duel
from verify import verify


def replay(seed):
    log = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()):
        duel.play(log, seed)
    return log.getvalue()


class Match(unittest.TestCase):
    def test_offline_seeds(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError):
            for seed in range(100):
                record = replay(seed)
                self.assertEqual(record, replay(seed))
                verify(record.splitlines())

    def test_invalid_moves(self):
        for moves in (["ramL", "bank"], ["lineL"], ["bank", "x"], ["bank"] * 3):
            with self.assertRaises(ValueError):
                duel.resolve(duel.initial(), moves)

    def test_clash(self):
        players = duel.initial()
        duel.resolve(players, ["scoutL", "scoutL"])
        for player in players:
            self.assertEqual(player, {"hp": [14, 14], "force": [0, 0], "energy": 1})

    def test_damage_and_carry(self):
        players = duel.initial()
        players[0]["energy"] = 5
        duel.resolve(players, ["ramR", "bank"])
        self.assertEqual(players[0]["force"], [0, 5])
        self.assertEqual(players[1]["hp"], [14, 10])
        duel.resolve(players, ["bank", "bank"])
        self.assertEqual(players[0]["force"], [0, 1])
        self.assertEqual(players[1]["hp"], [14, 6])

    def test_replay_tampering(self):
        lines = replay(10).splitlines()
        for bad in (
            lines[:2] + lines[-1:],
            lines[:-1] + ['{"result":"Wrong"}'],
            [lines[0].replace("14", "11")] + lines[1:],
        ):
            with self.assertRaises(ValueError):
                verify(bad)

    def test_local_model_move(self):
        player, enemy = duel.initial()
        state = {"you": player, "enemy": enemy, "turn": 1}
        with patch(
            "urllib.request.urlopen",
            return_value=io.BytesIO(b'{"response":"{\\"move\\":\\"scoutR\\"}"}'),
        ):
            self.assertEqual(duel.decide("Rush", state, 8, "sample"), "scoutR")
