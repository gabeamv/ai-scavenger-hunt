from scavenger_hunt.game.game import Game
from scavenger_hunt.game.game_state import GameState
import pytest
from scavenger_hunt.game.game import TARGET_POOL


def test_game_initial_state():
    # A new game waits in the menu with no target or running timer.
    game = Game()
    assert game.state is GameState.MENU 
    assert game.level == 1 
    assert game.skip_available is True 
    assert game.target is None
    assert game.level_deadline is None

def test_start_game():
    # Starting a game prepares level one and a fresh set of targets.
    game = Game()
    game.start_game(now=100.0)
    assert_game_started(game)
    
    
@pytest.mark.parametrize("previous_state", [GameState.WIN, GameState.LOSS])
def test_restart(previous_state):
    # Retrying after either outcome resets progress and replaces the old deadline.
    game = Game()
    game.state = previous_state
    game.level = 5
    game.target = "bottle"
    game.skip_available = False
    game.remaining_targets = []
    game.level_deadline = 90.0
    game.start_game(now=100.0)
    assert_game_started(game)

def assert_game_started(game: Game):
    assert game.level_deadline == 160.0
    assert game.state is GameState.PLAYING
    assert game.level == 1
    assert game.target in TARGET_POOL
    assert game.skip_available is True
    assert len(game.remaining_targets) == 5
    assert len(set(game.remaining_targets)) == len(game.remaining_targets)
    assert set(game.remaining_targets).issubset(TARGET_POOL) is True
    assert game.target not in game.remaining_targets

def test_skip_target():
    # Skipping consumes one unused target while preserving the level deadline.
    game = Game()
    game.start_game(now=100.0)
    og_target = game.target
    game.skip_target()
    assert game.level_deadline == 160.0
    assert game.target != og_target
    assert og_target not in game.remaining_targets
    assert game.target not in game.remaining_targets
    assert len(game.remaining_targets) == 4
    assert game.skip_available is False
    assert game.level == 1
    assert game.state is GameState.PLAYING

def test_skip_target_twice():
    # A second skip leaves the current target and remaining pool unchanged.
    game = Game()
    game.start_game(now=100.0)
    game.skip_target()
    targets = game.remaining_targets.copy()
    skip_target = game.target
    game.skip_target()
    skip_target_2 = game.target
    assert skip_target == skip_target_2
    assert game.skip_available is False
    assert game.level == 1
    assert game.state is GameState.PLAYING
    assert targets == game.remaining_targets


@pytest.mark.parametrize(
    "state",
    [GameState.MENU, GameState.LEVEL_COMPLETE, GameState.WIN, GameState.LOSS],
)
def test_skip_outside_playing(state: GameState) -> None:
    # Skipping outside active play leaves the target and skip allowance untouched.
    game = Game()
    game.start_game(now=100.0)
    game.state = state
    original_target = game.target
    remaining_targets = game.remaining_targets.copy()

    game.skip_target()

    assert game.target == original_target
    assert game.remaining_targets == remaining_targets
    assert game.skip_available is True
    assert game.level == 1
    assert game.state is state


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        (100.0, 60.0),
        (125.5, 34.5),
        (159.9, 0.1),
        (160.0, 0.0),
        (165.0, 0.0),
    ],
)
def test_remaining_time(now: float, expected: float) -> None:
    # Reading the countdown clamps it at zero without triggering a loss.
    game = Game()
    game.start_game(now=100.0)

    remaining = game.remaining_time(now)

    assert remaining == pytest.approx(expected)
    assert game.state is GameState.PLAYING


@pytest.mark.parametrize(
    ("now", "expected_state", "expected_deadline"),
    [
        (159.9, GameState.PLAYING, 160.0),
        (160.0, GameState.LOSS, None),
        (165.0, GameState.LOSS, None),
    ],
)
def test_update_timeout(
    now: float, expected_state: GameState, expected_deadline: float | None
) -> None:
    # Updating at or beyond the deadline ends play and clears the timer.
    game = Game()
    game.start_game(now=100.0)

    game.update(now)

    assert game.state is expected_state
    assert game.level_deadline == expected_deadline


@pytest.mark.parametrize(
    "state",
    [GameState.MENU, GameState.LEVEL_COMPLETE, GameState.WIN, GameState.LOSS],
)
def test_update_outside_playing(state: GameState) -> None:
    # An expired level timer has no effect outside active play.
    game = Game()
    game.state = state
    game.level_deadline = 160.0

    game.update(now=165.0)

    assert game.state is state
    assert game.level_deadline == 160.0
