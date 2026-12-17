# AI Scavenger Hunt

A desktop game where players race the clock to show household objects to a webcam. The Python package and smoke test are ready. The game has no playable interface yet.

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

The editable install makes changes under `src/scavenger_hunt/` available on the next Python run. The `dev` extra installs pytest. The smoke test should pass when Python can import the package.

In a new terminal, repeat the activation command. Repeat the install command when dependencies change.

## Project structure

- [src/scavenger_hunt/](src/scavenger_hunt/) contains the application package.
- [tests/](tests/) contains automated tests.
- [pyproject.toml](pyproject.toml) defines packaging, dependencies and pytest settings.
- [Discovery](docs/discovery.md) covers game rules and the roadmap.
- [Architecture](docs/architecture.md) covers the planned modules, threading and detection pipeline.
