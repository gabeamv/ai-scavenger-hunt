import tkinter as tk
from scavenger_hunt.game_controller import GameController
from scavenger_hunt.game.game import Game

def main():
    window = tk.Tk()
    window.title("AI Scavenger Hunt")
    width = 960
    height = 720
    window.geometry(f"{width}x{height}")
    window.minsize(width, height)
    game_controller = GameController(window, Game())
    game_controller.show_screen(game_controller.menu)
    window.mainloop()

if __name__ == "__main__":
    main()