from tkinter import ttk

class Menu(ttk.Frame):
    def __init__(self, parent, on_play):
        super().__init__(parent)
        self.title_label = ttk.Label(
            self, 
            text="AI Scavenger Hunt",
            font=("Arial", 32, "bold"),
            justify="center",
        )
        self.title_label.pack(pady=(60, 30))
        self.instructions_label = ttk.Label(
            self,
            text=(
            "Find the requested household object and show it to your webcam before time runs out.\n\n"
            "Complete all five levels to win!\n\n"
            "Each level gives you less time. You can skip one object per game."
            ),
            font=("Arial", 16),
            justify="center",
            wraplength=600
        )
        self.instructions_label.pack(pady=20)
        self.play_button = ttk.Button(
            self,
            text="Play",
            command=on_play
        )
        self.play_button.pack(pady=30)

    