# Resident Evil 3 Remake PS5 · 40 fps with ray tracing

For PS5 title **PPSA03953**, version **01.000.004**. The first patch requests 120 Hz output while the game uses its native ray tracing preset. The second requests a new frame every three refreshes after the game activates 120 Hz output. This targets 40 fps at 25 ms per frame and uses the stock render scale.

1. Install [PPSA03953.xml](PPSA03953.xml) using the [repository installation steps](../../README.md#install).
2. In RE3, set **Ray Tracing** to **On** and **High Frame Rate Mode** to **Off**.
3. Enable **120 Hz output with native ray tracing** in PS Patch System and relaunch the game. Check for 120 Hz output and visible RT reflections.
4. Enable **40 fps cap in 120 Hz output** alongside the first patch and relaunch again. PS Patch System should report **2 patches and 3 patch lines applied**. Check gameplay for a 25 ms frame cadence.

## Validation

The three edits were verified against a decrypted dump of this game version. Console validation is pending.
