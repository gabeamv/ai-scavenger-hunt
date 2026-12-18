from tkinter import ttk

class Results(ttk.Frame):
    def __init__(self, parent, on_try_again):
        super().__init__(parent)
        self.content_frame = ttk.Frame(self)
        self.content_frame.pack(expand=True)
        self.title_label = ttk.Label(
            self.content_frame, text="", font=("Arial", 32, "bold"), justify="center"
        )
        self.title_label.pack(pady=20)
        self.message_label = ttk.Label(
                self.content_frame, text="", font=("Arial", 16), justify="center"
            )
        self.message_label.pack(pady=10)
        self.try_again_button = ttk.Button(self.content_frame, text="Try Again", command=on_try_again)
        self.try_again_button.pack(pady=20)

    def show_result(self, won: bool) -> None:
        if won:
            self.title_label.config(text="Congratulations!")
            self.message_label.config(text="You completed all five levels!")
        else:
            self.title_label.config(text="You lose.")
            self.message_label.config(text="Better luck next time!")
