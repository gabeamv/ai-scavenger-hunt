from scavenger_hunt.ui.menu import Menu
from scavenger_hunt.ui.gameplay import Gameplay
from scavenger_hunt.ui.results import Results
from tkinter import ttk

class GameController():
    def __init__(self, window):
        self.window = window
        self.menu = Menu(window, self.start_game)
        self.gameplay = Gameplay(window, self.skip_target)
        self.results = Results(window, self.start_game)
        self.current_screen = None
        # Test
        self.window.bind("<w>", lambda event: self.end_game(True))
        self.window.bind("<l>", lambda event: self.end_game(False))

    def show_screen(self, screen: ttk.Frame):
        if self.current_screen:
            self.current_screen.pack_forget()
        self.current_screen = screen
        self.current_screen.pack(fill="both", expand=True)

    def start_game(self) -> None:
        self.show_screen(self.gameplay)

    def skip_target(self) -> None:
        print("Skip requested")

    def end_game(self, won: bool) -> None:
        self.results.show_result(won)
        self.show_screen(self.results)