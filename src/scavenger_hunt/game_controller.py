from scavenger_hunt.ui.menu import Menu
from scavenger_hunt.ui.gameplay import Gameplay
from scavenger_hunt.ui.results import Results
from scavenger_hunt.game.game import Game, GameState
from tkinter import ttk
import tkinter as tk
import time
import math
from scavenger_hunt.ai.inference_worker import InferenceWorker
from scavenger_hunt.camera.camera_service import CameraService
from scavenger_hunt.camera.frame_buffer import FrameBuffer

class GameController():
    def __init__(
            self, window: tk.Tk, game: Game, frame_buffer: FrameBuffer, 
            camera_service: CameraService, inference: InferenceWorker):
        self.window = window
        self.menu = Menu(window, self.start_game)
        self.gameplay = Gameplay(window, self.skip_target)
        self.results = Results(window, self.start_game)
        self.current_screen = None
        self.game = game
        self.detection_active = False
        self.frame_buffer = frame_buffer
        self.camera_service = camera_service
        self.inference = inference
        self.window.bind("<KeyPress-d>", self._start_detection)
        self.window.bind("<KeyRelease-d>", self._stop_detection)

    def show_screen(self, screen: ttk.Frame):
        if self.current_screen:
            self.current_screen.pack_forget()
        self.current_screen = screen
        self.current_screen.pack(fill="both", expand=True)

    def start_game(self) -> None:
        self.game.start_game(time.monotonic())
        self.show_screen(self.gameplay)
        self._tick()

    def skip_target(self) -> None:
        self.game.skip_target()

    def end_game(self, won: bool) -> None:
        self.results.show_result(won)
        self.show_screen(self.results)

    # Refresh gameplay UI to update based on state of game
    def _refresh_gameplay(self, now: float) -> None:
        self.gameplay.update_level(self.game.level)
        self.gameplay.update_target(self.game.target)
        self.gameplay.update_timer(math.ceil(self.game.remaining_time(now)))
        self.gameplay.update_skip(self.game.skip_available)

    # Refresh t he gameplay UI to update based on if it is a transition state
    def _refresh_transition(self, now: float) -> None:
        self.gameplay.show_level_complete()
        self.gameplay.update_timer(math.ceil(self.game.remaining_transition_time(now)))

    # Game tick that displays UI based on state
    def _tick(self) -> None:
        now = time.monotonic()
        self.game.update(now)
        if self.game.state is GameState.PLAYING:
            self._simulate_detection(now)
        if self.game.state is GameState.PLAYING:
            self._refresh_gameplay(now)
            self.window.after(50, self._tick)
        elif self.game.state is GameState.LEVEL_COMPLETE:
            self._refresh_transition(now)
            self.window.after(50, self._tick)
        elif self.game.state is GameState.WIN:
            self.end_game(True)
        elif self.game.state is GameState.LOSS:
            self.end_game(False)

    # simulating object detection for testing
    def _start_detection(self, event: tk.Event):
        self.detection_active = True

    def _stop_detection(self, event: tk.Event):
        self.detection_active = False

    def _simulate_detection(self, now: float) -> None:
        if self.detection_active:
            self.game.process_detection(self.game.target, 0.95, now, self.game.target_generation)
        else:
            self.game.process_detection(None, 0.0, now, self.game.target_generation)
