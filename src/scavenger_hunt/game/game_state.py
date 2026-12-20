from enum import Enum, auto

class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    LEVEL_COMPLETE = auto()
    WIN = auto()
    LOSS = auto()
    