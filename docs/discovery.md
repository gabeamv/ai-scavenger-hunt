# AI Scavenger Hunt

Build a clean, minimal desktop game for Windows, macOS, and Linux. The project serves as a hands-on learning exercise, a portfolio piece, and a game other people can play. Development and play must be free.

## MVP

1. Show instructions and a Play button. Let the player get ready before the countdown begins.
2. During play, show the live webcam feed, current level, randomly selected household item, and remaining time.
3. The player retrieves the item and shows it to the camera. Recognize it automatically without a capture button. Choose targets from household objects the pretrained model can recognize.
4. A correct detection before time expires clears the level. Each successive level gives the player less time.
5. Congratulate the player after five successful levels. If time runs out on any level, show “You lose. Better luck next time!”
6. Offer Try Again after either outcome to start a fresh game at level one.

## Original game rules

- Levels 1 through 5 last 60, 50, 40, 30, and 20 seconds respectively.
- Choose five unique household items. Allow one skip per game to replace a target with another unused item.
- Confirm a match after 0.5 seconds of continuous detection.
- After levels 1 through 4, show success and a three-second countdown before starting the next level.
- Omit scores, recorded times, statistics and profiles. Phase 7 can simply confirm whether anything needs saving.

## Phase 6 playtest

The player reported successful manual gameplay. The current working copy uses six targets and 100 ms confirmation. The original 500 ms rule and wider pool remain reference settings pending final tuning. A skip preserves the deadline. The preview shows all recognized classes. The player accepted delayed predictions for now. Windows and macOS camera backends are selectable. Physical macOS camera testing remains outstanding.

## Learning and technology

The developer writes the application code. The mentor explains concepts, guides practice, reviews work, and helps debug. Assume intermediate experience with Python, object-oriented programming, data structures and algorithms, desktop GUIs, Git and GitHub, and software architecture and design patterns.

Teach computer vision, machine learning, and automated testing from the basics. Use Python and explore OpenCV for webcam frames and PyTorch for pretrained model inference. Training a model is outside the MVP. Practice testing timers and level transitions with simulated detections before relying on a webcam.

Development hardware includes an Intel Core i5-13500, Radeon RX 6600, and 64 GB RAM. For Architecture, evaluate local CPU inference first. Measure responsiveness and recognition quality on real household items. Verify model redistribution terms before choosing weights for public release.

## Future direction

Consider a browser version after the desktop game. Keep game rules independent of the desktop interface so they can be tested separately.

## Roadmap

- Phase 1: Discovery
- Phase 2: Architecture
- Phase 3: Project Setup
- Phase 4: Frontend — complete. See the [playthrough check](../README.md#playthrough-check).
- Phase 5: Backend — complete with simulated detections
- Phase 6: AI Integration - implemented and manually verified
- Phase 7: Persistence - deferred
- Phase 8: Testing - deferred
- Phase 9: Deployment - deferred
- Phase 10: Polish - deferred

Next steps are an optional demo and GitHub publication. Further benchmarking moves to a separate project. Review weight redistribution terms before bundling models.

## End-of-phase documentation

At the end of every phase, complete these updates before handing off to the next phase.

1. Check the implementation and verification results. Update the README with current capabilities, setup, run and test instructions, and known limitations.
2. Update the architecture notes with implemented behavior, decisions, temporary workarounds and remaining integration work.
3. Update this roadmap and record any changes to requirements or assumptions. Keep planned features distinct from completed work.
4. Verify changed links and commands. Carry this checklist and unresolved items into the next phase's handoff.
