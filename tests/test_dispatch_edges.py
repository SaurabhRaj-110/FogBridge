"""FogBridge dispatch regression tests. Run unittest discovery from the repo root."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))
import engine


class DispatchEdges(unittest.TestCase):
    def test_arrival_at_departure_boards_but_next_minute_misses(self):
        state = dict(engine.initial(), counts=[1, 2, 1], capacity=4)
        # One waits five minutes, two board immediately, one misses.
        self.assertEqual(engine.evaluate(state, [0, 5, 6], 5), (3, 5, 45))

    def test_earlier_train_gets_last_seat_regardless_of_list_order(self):
        state = dict(engine.initial(), counts=[1, 1, 1], capacity=2)
        # Gate rider waits 8 minutes and the third group waits 6.
        self.assertEqual(engine.evaluate(state, [0, 7, 2], 8), (2, 14, 54))

    def test_equal_cost_favours_earlier_departure(self):
        state = dict(engine.initial(), counts=[8, 1, 1], capacity=10, limit=5)
        # Waiting five minutes costs 8 x 5, exactly one missed pickup.
        with patch.object(engine, "worlds", return_value=[([0, 5, 9], 1.0)]):
            result = engine.plan(state)
        self.assertEqual([r["loss"] for r in result["curve"]], [80, 88, 96, 104, 112, 80])
        self.assertEqual(result["best"]["d"], 0)

    def test_gate_readiness_does_not_guarantee_a_seat(self):
        state = dict(engine.initial(), counts=[2, 1, 1], capacity=2)
        with patch.object(engine, "worlds", return_value=[([0, 0, 0], 1.0)]):
            result = engine.plan(state)
        self.assertEqual(result["chance"], [100, 100, 100])
        self.assertEqual(result["best"]["boarded"], 2)
        self.assertEqual(result["best"]["loss"], 80)
