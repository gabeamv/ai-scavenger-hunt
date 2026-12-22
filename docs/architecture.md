# AI Scavenger Hunt architecture

The [game rules](discovery.md) guide this local desktop game. Phase 5 runs on the Tkinter main thread. The camera, inference workers and live preview described below are planned for Phase 6.

## Implemented frontend and backend

[`app.py`](../src/scavenger_hunt/app.py) creates a 960 × 720 Tk window and injects one [Game](../src/scavenger_hunt/game/game.py) into [GameController](../src/scavenger_hunt/game_controller.py). The controller switches between reusable [menu, gameplay and results frames](../src/scavenger_hunt/ui/) using `pack_forget()` and `pack()`.

Play and Try Again reset the session, sample six distinct targets from 20 and pop the first target. Each level change or successful skip consumes one more. A skip preserves the deadline and stays spent until retry.

### Controller loop

1. Start the first tick immediately. Each tick reads `time.monotonic()` once and calls `Game.update(now)` so timeout takes precedence.
2. During play, sample the temporary D-key flag. A held key reports the target with confidence 0.95. A released key reports a miss. The old win and loss shortcuts are disabled.
3. Read the resulting state again. Refresh gameplay or display **Object Found!** and disable Skip. Round remaining seconds upward for display only.
4. Schedule one more tick with `after(50, ...)` during play or transition. Win and loss display results and stop scheduling.

### Timing and target identity

Only one of `level_deadline` and `transition_deadline` can be active. The next level gets its full duration starting on the tick that advances it. Confirmation on level five ends play immediately.

`target_generation` starts at zero and increments on each target assignment, including retry. The game ignores mismatched generations before touching the detection streak. A successful skip, restart, timeout or confirmation clears the streak.

### Verification

The 71 automated cases include [controller integration tests](../tests/test_game_controller.py) with mocked widgets. A separate Windows smoke check exercised real Tk widgets, generated key events and a simulated clock through a skip, five levels, victory, retry and timeout. Use the [playthrough check](../README.md#playthrough-check) for physical keyboard behavior and visual review.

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
    PLAYING --> WIN : Match on level 5
    PLAYING --> LOSS : Time expires
    WIN --> PLAYING : Try Again at level 1
    LOSS --> PLAYING : Try Again at level 1
```

A match requires 0.5 seconds of continuous detection before time expires. The five levels allow 60, 50, 40, 30 and 20 seconds respectively.

The preview and inference columns describe Phase 6 behavior.

| State          | Live preview | Inference | Level timer | Target visible |
| -------------- | ------------ | --------- | ----------- | -------------- |
| MENU           | Off          | Off       | Off         | No             |
| PLAYING        | On           | On        | Running     | Yes            |
| LEVEL_COMPLETE | On           | Off       | Off         | No             |
| WIN        | Off          | Off       | Off         | No             |
| LOSS         | Off          | Off       | Off         | No             |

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

### Why we chose SSDLite first

We chose SSDLite320 MobileNet V3 Large for the first prototype because its low computational cost may let the CPU check for objects more frequently while keeping the live preview and controls responsive. The final choice depends on a local comparison with Faster R-CNN MobileNet V3 320 FPN.

TorchVision reports the following figures for its pretrained detectors. Higher box mAP indicates better detection across the COCO validation set. GFLOPS estimates computational work per image. Neither measure predicts how quickly our game will confirm a particular household item.

| Detector | GFLOPS | COCO box mAP | Role in the decision |
| --- | ---: | ---: | --- |
| [SSDLite320 MobileNet V3 Large](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html) | 0.58 | 21.3 | First choice for frequent CPU predictions. |
| [Faster R-CNN MobileNet V3 320 FPN](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_320_fpn.html) | 0.72 | 22.8 | Benchmark challenger. Its modest accuracy advantage may help maintain a detection streak. |
| [Faster R-CNN ResNet-50 FPN V2](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_resnet50_fpn_v2.html) | 280.37 | 46.7 | Higher accuracy, but the much larger compute requirement makes it a poor fit for the initial CPU shortlist. |

**Detection timing.** Longer inference leaves more time between observations. A player may have to hold an object longer before the next result confirms the 500 ms streak. A slower detector can still confirm sooner if it misses fewer observations. Every analyzed miss resets the streak, while a skipped frame leaves it intact.

**Smooth gameplay.** The preview can display 20–30 frames per second even when the detector analyzes fewer frames. The workers still share the CPU. Heavy inference can delay rendering and input handling, and a smooth preview can still show a box that trails a moving object.

### How we will decide

Prioritize reliable recognition among models that keep the game responsive.

1. Use the same short webcam clips for both models on the i5-13500. Include target-present and target-absent scenes, varied lighting and several household items. Label when each item is visible.
2. Warm up each model, use its prescribed preprocessing and keep CPU settings consistent. Measure median and 95th percentile inference latency, throughput and CPU usage.
3. Replay at real-time speed with the latest-frame buffer, 70% threshold and strict 500 ms rule. Compare successful confirmations, time to confirm and false level completions on target-absent clips. Measure preview FPS separately from inference throughput and check for visible stutter, delayed boxes and sluggish controls.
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

## Phase 6 integration

Replace the D-key simulation with one observation per analyzed frame. Select the requested label among detections and report a miss if absent. A tick without a new result must preserve the streak. Keep Tk and game mutations on the main thread.

Capture the target generation before inference and return it with the result. Discard mismatches before updating the overlay or game. Also ensure frames captured before the current target assignment cannot be relabeled with the new generation. Decide how to enforce frame freshness and deadline handling under inference latency, then test delayed results across skips, transitions and retries.
