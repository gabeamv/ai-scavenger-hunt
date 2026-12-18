# AI Scavenger Hunt architecture

The [MVP and game rules](discovery.md) guide this design. The desktop game runs locally on Windows, macOS and Linux. We chose Tkinter with ttk, a single-frame buffer and three threads in one Python process.

## Phase 4 frontend

[`app.py`](../src/scavenger_hunt/app.py) creates one Tkinter root window, constructs the controller, displays the menu and starts the event loop. The initial and minimum window size is 960 × 720.

[`GameController`](../src/scavenger_hunt/game_controller.py) creates three reusable sibling frames in [`ui/`](../src/scavenger_hunt/ui/). Its `show_screen()` method hides the current frame with `pack_forget()`, records the next frame and packs it to fill the window. On first display there is no previous frame to hide.

| Action | Controller behavior in Phase 4 |
|---|---|
| Play or Try Again | Both buttons receive `start_game` as a callback. It displays the existing gameplay frame. |
| Skip | The button calls `skip_target`, which prints a request to the terminal. |
| Lowercase `w` or `l` | Temporary window bindings call `end_game(won)` from any screen. It updates both results labels before showing the frame. |

The gameplay header exposes `update_level`, `update_target` and `update_timer`. The canvas reserves space for the camera preview. `show_level_complete()` displays “Object Found!” and disables Skip while preserving the displayed skip count. `update_skip(available)` sets the count and button state from the supplied value. Repeating an update leaves the same visible state.

Phase 5 will connect these methods to local game logic, reset the reused gameplay screen on each new run and retire the test shortcuts. The controller will schedule updates with Tkinter's `after()`. Game logic will calculate time remaining from monotonic deadlines. The camera and inference workers below are planned.

## Target architecture

```mermaid
flowchart TD
    UI[Tkinter and ttk] <-->|Actions and screen updates| Controller[Game controller]
    Controller <-->|Events and state| Rules[Game logic]
    Controller -->|Start and stop| Camera[OpenCV camera service]
    Camera --> Buffer[Latest frame]
    Buffer -->|Preview| UI
    Buffer --> Detector[PyTorch object detector]
    Controller -->|Enable or pause| Detector
    Detector -->|Detections| Controller
```

The controller coordinates the components. Game logic owns targets, timers, skips and level transitions. Keeping those rules independent of Tkinter and the camera lets us test them with a simulated clock and detections.

## Game states

```mermaid
stateDiagram-v2
    [*] --> MENU
    MENU --> PLAYING : Play
    PLAYING --> PLAYING : Use the one skip to replace the target
    PLAYING --> LEVEL_COMPLETE : Match on levels 1 to 4
    LEVEL_COMPLETE --> PLAYING : After 3 seconds reveal next target and start timer
    PLAYING --> VICTORY : Match on level 5
    PLAYING --> DEFEAT : Time expires
    VICTORY --> PLAYING : Try Again at level 1
    DEFEAT --> PLAYING : Try Again at level 1
```

A match requires 0.5 seconds of continuous detection before time expires. The five levels allow 60, 50, 40, 30 and 20 seconds respectively.

| State          | Live preview | Inference | Level timer | Target visible |
| -------------- | ------------ | --------- | ----------- | -------------- |
| MENU           | Off          | Off       | Off         | No             |
| PLAYING        | On           | On        | Running     | Yes            |
| LEVEL_COMPLETE | On           | Off       | Off         | No             |
| VICTORY        | Off          | Off       | Off         | No             |
| DEFEAT         | Off          | Off       | Off         | No             |

During LEVEL_COMPLETE, only the three-second transition countdown runs. The next target stays hidden until it ends.

Working assumptions for playtesting are that skipping preserves the remaining time and the camera is released on the menu and end screens.

## Webcam and inference pipeline

```mermaid
flowchart TD
    Webcam --> Capture[OpenCV captures a frame]
    Capture --> Buffer[Replace latest frame]
    Buffer --> Preview[Tkinter displays latest frame]
    Buffer --> Ready{Playing and detector ready?}
    Ready -->|Yes| New{Unprocessed frame available?}
    Ready -->|No| Wait[Wait for state change or inference completion]
    Wait --> Ready
    New -->|No| Fresh[Wait for a new frame]
    Fresh --> Ready
    New -->|Yes| Infer[Run PyTorch on latest frame]
    Infer --> Result[Send detections to controller]
    Result --> Ready
```

## Object detection and visual feedback

Use a pretrained PyTorch object detector to recognize the requested item anywhere in the frame. During PLAYING, draw a bounding box only around the detected target. Leave unrelated objects unmarked. Clear the overlay when the target disappears, changes or play pauses.

The box provides immediate feedback. Use an initial confidence threshold of 70% (score >= 0.70) for both the target box and the 0.5-second confirmation timer. Revisit the threshold during playtesting. Model selection remains open.

### Strict continuous detection

The first qualifying detection of the current target starts the confirmation timer. Each subsequent analyzed frame must also contain the target at or above the confidence threshold. A single miss resets confirmation immediately. The next qualifying detection starts a new streak. The level timer keeps running.

Confirm only on a qualifying observation at least 500 ms after the first in the streak, before the level expires. Frames skipped between inference runs do not count as misses. A skip or level change clears the streak.

## Phase 6 — CPU benchmark

Compare TorchVision's Faster R-CNN MobileNet V3 320 FPN and SSDLite320 MobileNet V3 Large before selecting a model. Prioritize reliable recognition among models that keep the game responsive.

1. Use the same short webcam clips for both models on the i5-13500. Include target-present and target-absent scenes, varied lighting and several household items. Label when each item is visible.
2. Warm up each model, use its prescribed preprocessing and keep CPU settings consistent. Measure median and 95th percentile inference latency, throughput and CPU usage.
3. Replay at real-time speed with the latest-frame buffer, 70% threshold and strict 500 ms rule. Compare successful confirmations, time to confirm and false level completions on target-absent clips. Check preview responsiveness.
4. Review redistribution terms for the pretrained weights before public release.

## Frame dropping

The detector takes the newest available unprocessed frame as soon as it is ready. The preview updates independently. The following example assumes 30 FPS capture and 200 ms per inference. These are illustrative numbers, not benchmark results.

```text
Captured frame     1   2   3   4   5   6   7   8   9  10  11  12  13
                   |                       |                       |
Inference starts   1                       7                      13
Time               0 ms                  200 ms                 400 ms
```

Frames 2 through 6 can appear in the preview while the detector processes frame 1. They never queue up for inference. If frame 7 is already available when inference finishes, the detector can use it immediately.

## Concurrency model

```mermaid
flowchart LR
    subgraph Process[One Python process]
        Camera[Camera thread] -->|Write| Buffer[Latest frame buffer]
        Buffer -->|Read| Main[Main thread - Tkinter and game logic]
        Buffer -->|Read| Worker[Inference thread]
        Worker -->|Publish| Queue[Detection results queue]
        Queue -->|Consume| Main
        Main -->|Enable or pause| Worker
    end
```

Start with local CPU inference and measure responsiveness on real hardware before deciding whether a separate process is necessary.

## Shared frame access

```text
                 Camera thread
                      |
                    write
                      v
             [Latest frame buffer]
                /            \
              read          read
               /                \
        Main thread       Inference thread
```

Use a mutex to protect publication and retrieval of the latest frame. The camera replaces the shared reference. Each reader takes a local reference under the lock, then releases it before rendering or running inference. This requires published frames to remain unchanged while readers use them. If capture reuses the same memory, publish a separate copy.

## Waiting for a new frame

The camera publishes each successful capture and increments `frame_id` under the same mutex. The inference thread tracks `last_processed_id`. Gaps are expected when inference runs slower than capture.

```mermaid
sequenceDiagram
    participant C as Camera thread
    participant B as Buffer and condition
    participant I as Inference thread
    I->>B: Check predicate under lock
    opt No eligible frame and still running
        I->>B: Wait and release lock
        C->>B: Lock, publish frame and ID, notify, unlock
        I->>B: Reacquire lock and recheck predicate
    end
    alt Shutdown requested
        I->>B: Release lock and exit
    else Eligible frame
        I->>B: Take frame reference, record ID and unlock
        I->>I: Run inference
    end
```

Use `threading.Condition` with the buffer mutex. The worker calls `wait_for` with the predicate `not running or (playing and frame_id != last_processed_id)`. Check shutdown first and break before taking another frame. Update the shared flags under the same lock and notify waiting workers when play resumes.

## Cooperative shutdown

```mermaid
sequenceDiagram
    participant M as Tkinter main thread
    participant C as Camera thread
    participant I as Inference thread
    M->>M: Lock, set running to False, notify_all, unlock
    par Camera cleanup
        C->>C: Return from capture, release webcam and exit
    and Inference cleanup
        I->>I: Wake or finish current inference, check flag and exit
    end
    M->>M: Join both workers outside the lock
    M->>M: Close the window
```

## Project layout

Create modules as their features are implemented. The repository uses a Python src layout.

```text
ai-scavenger-hunt/
├── docs/
│   ├── discovery.md
│   └── architecture.md
├── src/
│   └── scavenger_hunt/
│       ├── __init__.py
│       ├── app.py
│       ├── game_controller.py
│       ├── game/
│       │   ├── __init__.py
│       │   ├── game.py
│       │   └── game_state.py
│       ├── camera/
│       │   ├── __init__.py
│       │   ├── camera.py
│       │   └── frame_buffer.py
│       ├── ai/
│       │   ├── __init__.py
│       │   ├── detector.py
│       │   ├── faster_rcnn.py
│       │   └── ssdlite.py
│       └── ui/
│           ├── __init__.py
│           ├── menu.py
│           ├── gameplay.py
│           └── results.py
├── tests/
├── benchmarks/
├── .gitignore
├── pyproject.toml
└── README.md
```

Each `__init__.py` marks a regular package and can start empty. Both detector implementations share the interface in `ai/detector.py` so benchmarks can swap models without changing game logic.

## Open design questions

- How should the controller handle results that arrive after a skip or level change?
