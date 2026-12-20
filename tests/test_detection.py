import pytest

from scavenger_hunt.game.game import Game
from scavenger_hunt.game.game_state import GameState


@pytest.fixture
def game() -> Game:
    game = Game()
    game.start_game(now=0.0)
    return game


def detect_target(game: Game, now: float, confidence: float = 0.9) -> None:
    game.process_detection(game.target, confidence, now, game.target_generation)


@pytest.mark.parametrize("confidence, expected_start", [(0.699, None), (0.70, 0.0), (0.71, 0.0)])
def test_confidence_threshold(game, confidence, expected_start):
    # Only confidence scores of at least 70% start a streak.
    detect_target(game, 0.0, confidence)

    assert game.detection_started_at == expected_start
    assert game.state is GameState.PLAYING


@pytest.mark.parametrize("now", [0.5, 0.6])
def test_confirmation_requires_half_a_second(game, now):
    # A qualifying frame at or after 500 ms completes the level.
    detect_target(game, 0.0)
    detect_target(game, 0.499)
    assert game.state is GameState.PLAYING
    assert game.detection_started_at == 0.0

    detect_target(game, now, confidence=0.70)

    assert game.state is GameState.LEVEL_COMPLETE
    assert game.detection_started_at is None
    assert game.level_deadline is None


def test_timer_tick_alone_cannot_confirm(game):
    # Elapsed time alone cannot confirm a target without a fresh detection.
    detect_target(game, 1.0)
    game.update(now=2.0)

    assert game.state is GameState.PLAYING
    assert game.detection_started_at == 1.0


@pytest.mark.parametrize("miss", ["wrong label", "absent", "low confidence"])
def test_single_miss_restarts_confirmation(game, miss):
    # A single miss forces the next matching frame to start a fresh streak.
    detect_target(game, 1.0)
    if miss == "wrong label":
        game.process_detection(game.remaining_targets[0], 0.99, 1.4, game.target_generation)
    elif miss == "absent":
        game.process_detection(None, 0.0, 1.4, game.target_generation)
    else:
        detect_target(game, 1.4, confidence=0.699)

    assert game.detection_started_at is None
    detect_target(game, 1.5)
    assert game.state is GameState.PLAYING
    assert game.detection_started_at == 1.5
    detect_target(game, 2.0)
    assert game.state is GameState.LEVEL_COMPLETE


def test_only_successful_skip_resets_progress(game):
    # A rejected second skip preserves progress on the replacement target.
    detect_target(game, 1.0)
    generation = game.target_generation
    game.skip_target()
    assert game.detection_started_at is None
    assert game.target_generation == generation + 1

    detect_target(game, 1.5)
    game.skip_target()
    assert game.detection_started_at == 1.5
    assert game.target_generation == generation + 1


def test_restart_discards_previous_streak_and_results(game):
    # Restarting clears the streak and invalidates results from the previous game.
    generation = game.target_generation
    detect_target(game, 1.0)
    game.start_game(now=2.0)
    assert game.detection_started_at is None
    assert game.target_generation == generation + 1

    # Even a matching label from the previous game must be ignored.
    game.process_detection(game.target, 0.99, 2.1, generation)
    assert game.detection_started_at is None
    assert game.state is GameState.PLAYING


@pytest.mark.parametrize("offset", [-1, 1])
@pytest.mark.parametrize("result", ["match", "wrong label", "low confidence", "absent"])
def test_other_generations_cannot_start_reset_or_confirm(game, offset, result):
    # Results for other target assignments cannot start, interrupt, or finish a streak.
    previous_target = game.target
    game.skip_target()
    generation = game.target_generation + offset
    label, confidence = {
        "match": (game.target, 0.99),
        "wrong label": (previous_target, 0.99),
        "low confidence": (game.target, 0.1),
        "absent": (None, 0.0),
    }[result]

    game.process_detection(label, confidence, 0.5, generation)
    assert game.detection_started_at is None
    detect_target(game, 1.0)
    game.process_detection(label, confidence, 1.5, generation)
    assert game.detection_started_at == 1.0
    assert game.state is GameState.PLAYING
    detect_target(game, 1.6)
    assert game.state is GameState.LEVEL_COMPLETE


@pytest.mark.parametrize(
    "state", [GameState.MENU, GameState.LEVEL_COMPLETE, GameState.WIN, GameState.LOSS]
)
def test_detection_outside_playing_is_ignored(game, state):
    # Only active gameplay accepts detections.
    game.state = state
    detect_target(game, 1.0)
    assert game.state is state
    assert game.detection_started_at is None


@pytest.mark.parametrize("now", [60.0, 60.1])
def test_timeout_wins_even_if_detection_is_processed_first(game, now):
    # The deadline takes priority even when detection runs before the timer update.
    detect_target(game, 59.5)
    detect_target(game, now)
    assert game.state is GameState.PLAYING
    assert game.detection_started_at == 59.5

    game.update(now)
    assert game.state is GameState.LOSS
    assert game.detection_started_at is None
    assert game.level_deadline is None


def test_confirmation_just_before_timeout(game):
    # A qualifying observation just before the deadline can still complete the level.
    detect_target(game, 59.4)
    detect_target(game, 59.999)
    assert game.state is GameState.LEVEL_COMPLETE
