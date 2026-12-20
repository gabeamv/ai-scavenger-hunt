# AI Scavenger Hunt

Play five timed scavenger hunt levels on your desktop. Phase 5 uses the **D** key to simulate showing the requested object. The black preview area is reserved for Phase 6. This build uses no camera or AI model.

## Development setup

Use Python 3.11 or newer with Tkinter. Development so far uses Python 3.13 on Windows. Run these commands from the repository root.

### Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### macOS and Linux (bash or zsh)

```sh
python3 -m venv .venv
source .venv/bin/activate
```

### Install and verify

With the environment active, run these commands on any platform.

```sh
python -m pip install -e ".[dev]"
python -m tkinter
python -m pytest -v
```

Close the Tkinter demo window to continue. If the window fails to open, check that your Python installation includes Tk support and that a graphical display is available.

The editable install makes changes under `src/scavenger_hunt/` available on the next Python run. The `dev` extra installs pytest. The 71 Phase 5 cases cover imports, game rules, detection, progression and controller callbacks. Controller tests use a simulated clock and mocked screens.

In a new terminal, repeat the activation command. Repeat the install command when dependencies change.

## Run the game

With the environment active, run this command from the repository root.

```sh
python -m scavenger_hunt.app
```

### Playthrough check

1. Select **Play**. Check that level 1 starts at 60 seconds with a random target.
2. Select **Skip (1)**. The target changes, the timer continues and Skip stays disabled for the rest of the game.
3. Focus the game window. Tap lowercase `d` briefly, then release it. A short tap should leave the level unchanged.
4. Hold **D** without Shift for at least half a second until **Object Found!** appears. Release the key during the three-second countdown. The next level reveals a new target.
5. Repeat through levels 2–5 with 50, 40, 30 and 20 seconds respectively. The fifth confirmation shows victory immediately.
6. Select **Try Again**. Check that level 1 starts with a fresh skip. Let time expire to see the loss screen, then retry.

### Simulation limits

Holding D across a transition also simulates the next target. Release it before switching windows so the game receives the key release. Recognition quality, camera behavior and inference performance remain untested.

## Project structure

- [src/scavenger_hunt/](src/scavenger_hunt/) contains the application package.
- [tests/](tests/) contains automated tests.
- [pyproject.toml](pyproject.toml) defines packaging, dependencies and pytest settings.
- [Discovery](docs/discovery.md) covers game rules and the roadmap.
- [Architecture](docs/architecture.md) covers the frontend, game logic and planned camera and inference pipeline.
