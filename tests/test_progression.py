import pytest

from scavenger_hunt.game.game import Game
from scavenger_hunt.game.game_state import GameState


def confirm_target(game: Game, now: float) -> None:
    target = game.target
    generation = game.target_generation
    game.process_detection(target, 0.9, now - 0.5, generation)
    game.process_detection(target, 0.9, now, generation)


@pytest.fixture
def transitioning_game() -> Game:
    game = Game()
    game.start_game(now=100.0)
    confirm_target(game, now=125.5)
    return game


@pytest.mark.parametrize(
    "now, expected",
    [(125.5, 3.0), (126.5, 2.0), (128.25, 0.25), (128.5, 0.0), (129.0, 0.0)],
)
def test_reading_countdown_does_not_advance(transitioning_game, now, expected):
    # Reading the transition countdown never advances the level.
    game = transitioning_game
    assert game.remaining_transition_time(now) == expected
    assert game.state is GameState.LEVEL_COMPLETE
    assert game.transition_deadline == 128.5
    assert game.level_deadline is None
    assert game.level == 1


def test_transition_preserves_target_until_deadline(transitioning_game):
    # The current target and remaining pool stay unchanged until the transition ends.
    game = transitioning_game
    target = game.target
    remaining = game.remaining_targets.copy()
    generation = game.target_generation

    game.update(now=128.499)

    assert game.state is GameState.LEVEL_COMPLETE
    assert game.level == 1
    assert game.target == target
    assert game.remaining_targets == remaining
    assert game.target_generation == generation


@pytest.mark.parametrize("now", [128.5, 129.0])
def test_transition_advances_once_and_grants_full_duration(transitioning_game, now):
    # Even a delayed tick advances exactly once and gives the next level its full duration.
    game = transitioning_game
    generation = game.target_generation
    game.update(now)
    game.update(now)

    assert game.state is GameState.PLAYING
    assert game.level == 2
    assert game.target_generation == generation + 1
    assert game.level_deadline == now + 50.0
    assert game.transition_deadline is None
    assert game.remaining_transition_time(now) == 0.0


@pytest.mark.parametrize("skip_level", [None, 1, 3, 5])
def test_five_level_game_ends_in_stable_win(skip_level):
    # Five unique level completions end in victory regardless of when the skip is used.
    game = Game()
    now = 100.0
    game.start_game(now)
    seen = set()

    for level, duration in enumerate((60, 50, 40, 30, 20), start=1):
        assert game.state is GameState.PLAYING
        assert game.level == level
        assert game.level_deadline == now + duration
        assert game.transition_deadline is None
        assert game.detection_started_at is None
        assert game.target_generation == len(seen) + 1
        assert game.skip_available == (skip_level is None or level <= skip_level)
        assert game.target not in seen
        seen.add(game.target)

        if level == skip_level:
            game.skip_target()
            assert game.skip_available is False
            assert game.target not in seen
            seen.add(game.target)
            assert game.target_generation == len(seen)

        now += 1.0
        confirm_target(game, now)
        assert game.level == level
        assert game.level_deadline is None
        assert game.detection_started_at is None
        assert game.target_generation == len(seen)
        if level < 5:
            assert game.state is GameState.LEVEL_COMPLETE
            assert game.transition_deadline == now + 3.0
            now += 3.0
            game.update(now)

    assert game.state is GameState.WIN
    assert game.transition_deadline is None
    remaining = game.remaining_targets.copy()
    game.update(now + 3.0)
    game.update(now + 60.0)
    assert game.state is GameState.WIN
    assert game.level == 5
    assert game.target_generation == len(seen)
    assert game.remaining_targets == remaining
