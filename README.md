# AI Scavenger Hunt

Find five household objects before time runs out. Show each target to your webcam and watch the detector draw labeled boxes in the live preview. Inference runs locally.

The game uses camera index 0 with DirectShow on Windows or AVFoundation on macOS. You need a webcam and camera permission. The first run of each model needs internet access to download the pretrained weights into PyTorch's user cache.

## Development setup

Use Python 3.11 or newer with Tkinter. Development so far uses Python 3.13 on Windows. Run these commands from the repository root.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### macOS and Linux

The camera backend currently supports macOS and Windows. Linux users can set up the development environment.

```sh
python3 -m venv .venv
source .venv/bin/activate
```

#### Tkinter on macOS with Homebrew

[Tkinter](https://docs.python.org/3/library/tkinter.html) is an optional part of Python. Installing the project with pip cannot add missing Tk support. With the virtual environment active, check your Python version and try opening the Tkinter demo.

```sh
python --version
python -m tkinter
```

If the demo opens, close it and continue. If Python reports that `_tkinter` is missing and you installed Python with Homebrew, install the matching `python-tk` formula. For [Homebrew Python 3.13](https://formulae.brew.sh/formula/python-tk@3.13), run the following commands. For another version, replace `3.13` with your Python major and minor version.

```sh
brew install python-tk@3.13
python -m tkinter
```

### Install and verify

With the environment active, run these commands on any platform.

```sh
python -m pip install -e ".[dev]"
python -m tkinter
python -m pytest -v
```

Close the Tkinter demo window to continue. If the window fails to open, check that your Python installation includes Tk support and that a graphical display is available.

The editable install makes changes under `src/scavenger_hunt/` available on the next Python run. The `dev` extra installs pytest. The current suite reports 59 passes, two failures against the original half-second rule and ten setup errors in controller tests that still use the old constructor.

In a new terminal, repeat the activation command. Repeat the install command when dependencies change.

## Run the game

With the environment active, run this command from the repository root.

```sh
python -m scavenger_hunt.app
```

Enter **0** for SSDLite or **1** for Faster R-CNN in the terminal. Use a number even though the model prompt mentions quitting with q. Next, select **0** for Windows or **1** for macOS. The model loads before the menu appears.

### Playthrough check

1. Select **Play**. The camera starts and the first level gives you 60 seconds.
2. Hold the requested item in view. The current pool is bottle, cup, bowl, cell phone, remote and teddy bear. Boxes appear for all recognized objects at 70% confidence or higher. Only the target counts.
3. Keep the target visible until **Object Found!** appears. The current build requires matching observations spanning at least 100 ms. A newly observed miss resets the streak.
4. Try **Skip** once. It changes the target and preserves remaining time.
5. After each three-second transition, check the next timer. Levels 2 through 5 give you 50, 40, 30 and 20 seconds. The fifth match wins immediately.
6. Select **Try Again**, let the timer expire, and check that you can retry after losing. The camera should release on results or window close.

### Known limitations

The preview uses the original camera resolution. Boxes can lag moving objects. Delayed results can count after a skip, and the UI can miss intermediate detections. See [architecture](docs/architecture.md) for details.

## Project structure

- [src/scavenger_hunt/](src/scavenger_hunt/) contains the application package.
- [tests/](tests/) contains automated tests.
- [pyproject.toml](pyproject.toml) defines packaging, dependencies and pytest settings.
- [Discovery](docs/discovery.md) covers game rules and the roadmap.
- [Architecture](docs/architecture.md) covers the frontend, game logic and live camera and inference pipeline.
