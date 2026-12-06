"""The controller drives the launcher only while it is in front and no game runs (thp8_builder/launcher/padgate.py)."""
import importlib.util
import os
import unittest

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "thp8_builder", "launcher", "padgate.py")
spec = importlib.util.spec_from_file_location("padgate", PATH)      # the launcher package itself needs imgui-bundle
padgate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(padgate)


class Gate(unittest.TestCase):
    def setUp(self):
        self.front, self.now = True, 100.0
        self.g = padgate.PadGate(in_front=lambda: self.front, clock=lambda: self.now)

    def settle(self, running=False):
        self.g.update(running)
        self.now += padgate.GRACE_S * 1.1
        return self.g.update(running)

    def test_open_in_front(self):
        self.assertTrue(self.settle())

    def test_closed_at_once_behind_another_window(self):
        self.settle()
        self.front = False
        self.assertFalse(self.g.update(False))
        self.now += 60
        self.assertFalse(self.g.update(False))

    def test_closed_while_the_game_runs_even_in_front(self):
        self.settle()
        self.assertFalse(self.g.update(True))
        self.assertFalse(self.settle(running=True))

    def test_the_press_that_quit_the_game_does_not_reach_play(self):
        self.settle()
        self.g.update(True)
        self.assertFalse(self.g.update(False))
        self.now += padgate.GRACE_S * 0.9
        self.assertFalse(self.g.update(False))
        self.now += padgate.GRACE_S * 1.1
        self.assertTrue(self.g.update(False))

    def test_a_short_loss_of_focus_starts_the_wait_again(self):
        self.settle()
        self.front = False
        self.g.update(False)
        self.front = True
        self.assertFalse(self.g.update(False))
        self.assertTrue(self.settle())


if __name__ == "__main__":
    unittest.main()
