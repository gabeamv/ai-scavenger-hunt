from scavenger_hunt.game.game_state import GameState
import random

TARGET_POOL = (
    "bottle", "cup", "bowl", "cell phone", "remote",
    "teddy bear", #"orange", "carrot", "mouse", "keyboard",
    #"banana", "spoon", "book", "clock", "toothbrush",
    #"backpack", "handbag", "umbrella", "apple", "sports ball"
)

LEVEL_DURATIONS = (60, 50, 40, 30, 20)
CONFIDENCE_THRESHOLD = 0.70
CONFIRMATION_DURATION = 0.1
TRANSITION_DURATION = 3.0

class Game:
    def __init__(self) -> None:
        self.state: GameState = GameState.MENU
        self.level: int = 1
        self.target: str | None = None
        self.skip_available: bool = True
        self.remaining_targets: list[str] = []
        self.level_deadline: float | None = None
        self.detection_started_at: float | None = None
        self.target_generation = 0
        self.transition_deadline: float | None = None

    def start_game(self, now: float) -> None:
        self.state = GameState.PLAYING
        self.level = 1
        self.skip_available = True
        self.remaining_targets = random.sample(TARGET_POOL, 6)
        self.target = self.remaining_targets.pop()
        self.level_deadline = now + LEVEL_DURATIONS[self.level - 1]
        self.detection_started_at = None
        self.target_generation += 1
        self.transition_deadline = None

    def skip_target(self):
        if self.state is GameState.PLAYING and self.skip_available:
            self.target = self.remaining_targets.pop()
            self.skip_available = False
            self.detection_started_at = None
            self.target_generation += 1

    def remaining_time(self, now: float) -> float:
        if self.level_deadline is not None:
            return max(0.0, self.level_deadline - now)
        return 0.0

    def remaining_transition_time(self, now: float) -> float:
        if self.transition_deadline is not None:
            return max(0.0, self.transition_deadline - now)
        return 0.0

    def update(self, now: float) -> None:
        if self.state is GameState.PLAYING and self.remaining_time(now) <= 0.0:
            self.state = GameState.LOSS
            self.level_deadline = None
            self.detection_started_at = None
        elif (self.state is GameState.LEVEL_COMPLETE and self.transition_deadline is not None 
              and self.transition_deadline - now <= 0):
            self._advance_level(now)

    def process_detection(self, label: str | None, confidence: float, now: float, generation: int) -> None:
        if generation != self.target_generation:
            return
        if self.state is not GameState.PLAYING:
            return
        if self.remaining_time(now) <= 0.0:
            return
        if label != self.target or confidence < CONFIDENCE_THRESHOLD:
            self.detection_started_at = None
            return
        elif confidence >= CONFIDENCE_THRESHOLD and self.detection_started_at is None:
            self.detection_started_at = now
            return
        elapsed = now - self.detection_started_at
        if elapsed >= CONFIRMATION_DURATION:
            if self.level == 5:
                self.state = GameState.WIN
                self.transition_deadline = None
            else:
                self.state = GameState.LEVEL_COMPLETE
                self.transition_deadline = TRANSITION_DURATION + now
            self.detection_started_at = None
            self.level_deadline = None
            
    def _advance_level(self, now: float) -> None:
        self.level += 1
        self.target = self.remaining_targets.pop()
        self.target_generation += 1
        self.level_deadline = now + LEVEL_DURATIONS[self.level - 1]
        self.detection_started_at = None
        self.transition_deadline = None
        self.state = GameState.PLAYING