from tkinter import ttk
import tkinter as tk

class Gameplay(ttk.Frame):
    def __init__(self, parent, on_skip):
        super().__init__(parent)
        # Header
        self.header_frame = ttk.Frame(self)
        self.header_frame.pack(fill="x",  padx=20, pady=20)
        for i in range(3):
            self.header_frame.columnconfigure(i, weight=1, uniform="header")
        self.level_label = ttk.Label(self.header_frame, text=f"Level 1/5", font=("Arial", 16, "bold"),)
        self.level_label.grid(column=0, row=0, sticky="w")
        self.target_label = ttk.Label(self.header_frame, text=f"Find: Bottle", font=("Arial", 20, "bold"))
        self.target_label.grid(column=1, row=0)
        self.timer_label = ttk.Label(self.header_frame, text=f"60s", font=("Arial", 16, "bold"))
        self.timer_label.grid(column=2, row=0, sticky="e")

        # Canvas
        self.preview_canvas = tk.Canvas(self, bg="black", highlightthickness=0)
        self.preview_canvas.pack(padx=20, pady=10, fill="both", expand=True)

        self.skip_button = ttk.Button(self, text="Skip (1)", command=on_skip)
        self.skip_button.pack(pady=20)

    def update_level(self, level: int) -> None:
        self.level_label.config(text=f"Level {level}/5", font=("Arial", 16, "bold"))

    def update_target(self, target: str) -> None:
        self.target_label.config(text=f"Find: {target}", font=("Arial", 20, "bold"))

    def update_timer(self, seconds: int) -> None:
        self.timer_label.config(text=f"{seconds}s", font=("Arial", 16, "bold"))

    def show_level_complete(self) -> None:
        self.target_label.config(text="Object Found!")
        self.skip_button.config(state="disabled")

    def update_skip(self, available: bool) -> None:
        if not available:
            self.skip_button.config(text="Skip (0)", state="disabled")
        else:
            self.skip_button.config(text="Skip (1)", state="normal")
