# Resident Evil 3 Remake PS5 · 40 fps with ray tracing

For PS5 title **PPSA03953**, version **01.000.004**. The first patch requests 120 Hz output while the game uses its native ray tracing preset. The second requests a new frame every three refreshes after the game activates 120 Hz output. This targets 40 fps at 25 ms per frame and uses the stock render scale.

1. Install [PPSA03953.xml](PPSA03953.xml) using the [repository installation steps](../../README.md#install).
2. In PS Patch System, enable **120 Hz output with native ray tracing** and **40 fps cap in 120 Hz output**.
3. In RE3, set **Ray Tracing** to **On** and **High Frame Rate Mode** to **Off**. Close and relaunch after changing the patch selection.

PS Patch System should report **2 patches and 3 patch lines applied**. Check the TV for 120 Hz output and gameplay for a 25 ms frame cadence.

## Validation

All three edits were verified against the game dump. Ray tracing, 120 Hz output, and the 40 fps cap were tested together on a launch-model PS5.
