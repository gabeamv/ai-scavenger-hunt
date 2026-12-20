from unittest.mock import Mock, patch

import pytest

from scavenger_hunt import game_controller
from scavenger_hunt.game.game import Game
from scavenger_hunt.game.game_state import GameState


class ControllerSession:
    """Drive the real controller through its registered callbacks without a Tk window."""

    def __init__(self, menu, gameplay, results, clock):
        self.clock = clock
        self.clock.monotonic.return_value = 100.0
        self.window = Mock()
        self.game = Game()
        self.controller = game_controller.GameController(self.window, self.game)
        self.controller.show_screen(self.controller.menu)
        self.ui = self.controller.gameplay
        self.results = self.controller.results
        self.play = menu.call_args.args[1]
        self.skip = gameplay.call_args.args[1]
        self.retry = results.call_args.args[1]
        self.keys = {binding.args[0]: binding.args[1] for binding in self.window.bind.call_args_list}

    def hold_d(self, held):
        event = "<KeyPress-d>" if held else "<KeyRelease-d>"
        self.keys[event](Mock())

    def tick(self, now):
        self.window.after.assert_called_once_with(50, self.controller._tick)
        callback = self.window.after.call_args.args[1]
        self.window.after.reset_mock()
        self.ui.reset_mock()
        self.clock.monotonic.return_value = now
        callback()


@pytest.fixture
def session():
    with (
        patch.object(game_controller, "Menu", autospec=True) as menu,
        patch.object(game_controller, "Gameplay", autospec=True) as gameplay,
        patch.object(game_controller, "Results", autospec=True) as results,
        patch.object(game_controller, "time") as clock,
    ):
        yield ControllerSession(menu, gameplay, results, clock)


def test_menu_tick(session):
    # An idle menu must never show a loss or start a countdown.
    session.controller._tick()
    assert session.controller.current_screen is session.controller.menu
    session.results.show_result.assert_not_called()
    session.window.after.assert_not_called()


def test_play(session):
    # Play renders the first target immediately and starts one update loop.
    session.play()
    assert session.controller.current_screen is session.ui
    session.controller.menu.pack_forget.assert_called_once()
    session.ui.pack.assert_called_once()
    session.ui.update_level.assert_called_once_with(1)
    session.ui.update_target.assert_called_once_with(session.game.target)
    session.ui.update_timer.assert_called_once_with(60)
    session.ui.update_skip.assert_called_once_with(True)
    session.window.after.assert_called_once_with(50, session.controller._tick)


@pytest.mark.parametrize("now, seconds", [(100.1, 60), (129.5, 31), (159.99, 1)])
def test_timer_display(session, now, seconds):
    # The display rounds partial seconds upward until the deadline.
    session.play()
    session.tick(now)
    session.ui.update_timer.assert_called_once_with(seconds)


def test_skip(session):
    # The next tick displays the replacement target and disables skip without adding time.
    session.play()
    original = session.game.target
    session.tick(105.0)
    session.skip()
    session.tick(105.05)
    assert session.game.target != original
    session.ui.update_target.assert_called_once_with(session.game.target)
    session.ui.update_skip.assert_called_once_with(False)
    session.ui.update_timer.assert_called_once_with(55)
    assert session.game.level_deadline == 160.0


def test_interrupted_hold(session):
    # Releasing D between ticks that observe separate holds resets the confirmation clock.
    session.play()
    session.hold_d(True)
    session.tick(101.0)
    session.hold_d(False)
    session.tick(101.3)
    assert session.game.detection_started_at is None
    session.hold_d(True)
    session.tick(103.0)
    session.tick(103.499)
    assert session.game.state is GameState.PLAYING
    session.tick(103.5)
    assert session.game.state is GameState.LEVEL_COMPLETE


def test_transition_display(session):
    # Confirmation immediately displays three seconds and hides the next target until play resumes.
    session.play()
    session.hold_d(True)
    session.tick(101.0)
    session.tick(101.5)
    session.ui.show_level_complete.assert_called_once()
    session.ui.update_timer.assert_called_once_with(3)
    session.ui.update_target.assert_not_called()
    session.hold_d(False)
    session.tick(104.4)
    session.ui.update_timer.assert_called_once_with(1)
    session.ui.update_target.assert_not_called()
    session.tick(104.5)
    session.ui.update_level.assert_called_once_with(2)
    session.ui.update_target.assert_called_once_with(session.game.target)
    session.ui.update_timer.assert_called_once_with(50)


@pytest.mark.parametrize("won", [True, False])
def test_results_and_retry(session, won):
    # Victory and timeout stop the loop immediately, then Try Again starts exactly one fresh loop.
    session.play()
    session.skip()
    if won:
        for level in range(5):
            start = 101.0 + level * 4
            session.hold_d(True)
            session.tick(start)
            session.tick(start + 0.5)
            session.hold_d(False)
            if level < 4:
                session.tick(start + 3.5)
    else:
        session.hold_d(True)
        session.tick(159.5)
        session.tick(160.0)
        session.hold_d(False)

    assert session.controller.current_screen is session.results
    session.results.show_result.assert_called_once_with(won)
    session.ui.update_timer.assert_not_called()
    session.window.after.assert_not_called()

    generation = session.game.target_generation
    session.clock.monotonic.return_value = 200.0
    session.retry()
    assert session.controller.current_screen is session.ui
    assert session.game.target_generation == generation + 1
    assert session.game.level_deadline == 260.0
    session.ui.update_level.assert_called_once_with(1)
    session.ui.update_skip.assert_called_once_with(True)
    session.window.after.assert_called_once_with(50, session.controller._tick)
