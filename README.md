# Simulator

An experimental simulator for empathetic robots.

Run with the `sym` conda environment:

```bash
conda activate sym
python src/main.py
```

The interface uses Dear ImGui (`imgui`) with an OpenGL 2.1 compatibility context.
The toolbar provides Pause/Resume, Fit scene and an Inspector toggle. Click a scene
object or select one in the sidebar to open its inspector; several objects can stay
open in closable tabs. Numeric edits are committed with Enter or when leaving the
field. Robot controls, the state vector, decision counters and knowledge are shown
in the inspector. Its content scrolls independently of the scene.

`empathy_enabled: true` in `src/config.yaml` sets the initial empathy state for the
default scenario and its GUI checkbox. Set it to `false` to start with empathy disabled.
"Enable empathy", below "Enable obstacles", follows that initial setting. Unchecking it
skips step 3.1 in every robot's policy; subsequent decision attempts go directly to
step 3.2. The state-change check and learning remain unchanged. The same setting is
available without the GUI as `simulation.empathy_enabled = False`, or on an isolated
policy as `EmpathyPolicy(empathy_enabled=False)`.

Space pauses/resumes the experiment and F fits the scene when keyboard focus is
outside an editor. Mouse input over GUI panels and popups is reserved for ImGui.
The scene has its own viewport, so panels never cover the simulation area.

`view/imgui_renderer.py` owns the ImGui context, pygame input adapter, scene texture
and OpenGL presentation. `view/imgui_theme.py` defines the shared theme and font.
Panel layout stays in `WorldControlsPanel`, experiment controls in `MainControls`,
and object tabs in `ObjectControlsManager` / `ObjectInspector`. Editable fields are
declared by `IInspectable.get_editable_fields()`. The former `pygame_gui` dependency
and its theme-file generation have been removed.

The OpenGL binding is selected to match SDL's X11 or Wayland driver unless an explicit
`PYOPENGL_PLATFORM` is provided. GUI integration tests use SDL's offscreen driver and
EGL on Linux/Mesa; the algorithm and headless simulation tests do not initialize GL.

The scene uses supersampling and filtered sprite rotation to smooth edges. Set
`rendering.supersampling` in `src/config.yaml` to `2` (default), `3`, or `4` for
higher rendering resolution, or `1` to disable supersampling. Higher values use
more memory and rendering time. Coordinates, sensor ranges and collision geometry
remain in world units. The controls render separately at the window resolution.

Use the mouse wheel to zoom between 20% and 500%. Resizing the window preserves
the zoom; space around the world stays visible when the whole scene fits. The
initial view fits the entire world into the available scene viewport. Interface
dimensions and font size can be changed under `controls_panel` in `src/config.yaml`.

The code separates three responsibilities:

- `core/robot_state.py`: robot pose, physical parameters, kinematics and collision geometry.
- `simulation.py`: sensor updates, robot control, movement, collisions, stop detection and experiment results.
- `core/empathy_policy.py`: knowledge, learning and empathetic decisions. It uses only Python's standard library
  and the algorithm's data types; it does not import Pygame, sensors, configuration or the simulation engine.

`core/robot.py` converts sensor measurements into observations, calls the policy and executes the returned
`Action` using its actuators. `Decision` also contains the decision kind and selected neighbour for the
current step. When no new decision is attempted, the active action continues and `kind` is `None`.
`Goal.action` is now an `Action` enum instead of a bound robot method.

The original algorithm numbering is retained in the policy's method names and
`step()` flow: 0 snapshots the previous state, 1 accepts the sensor-derived state,
2 detects significant changes, 3 selects a decision (3.1 considering neighbours,
3.2 using the robot's own state), and 4 learns. Sensor measurements are assessed
by `Robot` before the policy call. Steps 5 (action execution) and 6 (actuator updates)
remain in `Robot.update()`.

`world.py` handles the window, rendering and user input. Robot, obstacle and target views refer to shared
models; drawing never advances physics. Sensors retain their drawing methods, so the existing simulated
sensor configuration still requires Pygame to be installed. It can run without initializing graphics or
opening a window. Measurements use simulation models rather than views or GUI widgets.

Run the default scenario without a window:

```bash
PYTHONPATH=src python - <<'PY'
from scenarios import create_default_simulation

simulation = create_default_simulation(random_seed=42)
for _ in range(2400):
    simulation.step(1 / 24)
    if simulation.finished:
        break
print(simulation.decision_stats())
with open("report_42.txt", "w", encoding="utf-8") as report:
    simulation.write_report(report)
PY
```

Pass an existing simulation to `World(simulation=simulation)` to visualize it. The default scenario retains
the original sequential robot updates, random sampling, per-step learning, reward `0.55` and GUI timestep.
The existing obstacle toggle is forwarded to `simulation.obstacles_enabled`; its collision behavior is
preserved. Changing these experiment rules is separate from this structural refactor.

Run all tests with `python -m unittest discover -s tests -v`. The regression fixture in
`tests/fixtures/simulation_reference.json` records hashes of pre-refactor trajectories for three seeds,
including poses, state vectors, knowledge, actions, actuators, bumper states, counters and RNG state.
