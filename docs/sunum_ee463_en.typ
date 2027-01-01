#set document(
  title: "EE 463 - ROS 2 Jazzy + Gazebo Cart-Pole Presentation",
  author: "Bora Toker",
)

#let ink = rgb("#09090B")
#let muted = rgb("#52525B")
#let subtle = rgb("#A1A1AA")
#let line-gray = rgb("#D4D4D8")
#let surface = rgb("#F4F4F5")
#let crimson = rgb("#B91C1C")
#let crimson-soft = rgb("#FEF2F2")

#set page(
  paper: "presentation-16-9",
  margin: (top: 12mm, bottom: 11mm, left: 15mm, right: 15mm),
  fill: white,
  footer: context {
    let pg = counter(page).get().first()
    if pg > 1 {
      block(
        width: 100%,
        inset: (top: 3mm),
        stroke: (top: 0.4pt + line-gray),
      )[
        #set text(font: "IBM Plex Mono", size: 7.5pt, fill: muted)
        #grid(
          columns: (1fr, auto, 1fr),
          align(left)[EE 463 · ROS 2 Jazzy + Gazebo Cart-Pole],
          align(center)[IZTECH · Electronics & Communication Engineering],
          align(right)[#pg / #counter(page).final().first()],
        )
      ]
    }
  },
)

#set text(
  font: "IBM Plex Sans",
  size: 9.5pt,
  fill: ink,
  lang: "en",
  number-type: "lining",
  number-width: "tabular",
)
#set par(leading: 0.6em)

// Helper: slide header
#let slide-header(section-num, section-label, title) = {
  grid(
    columns: (1fr, auto),
    align: bottom,
    [
      #text(font: "IBM Plex Mono", size: 7.5pt, weight: "medium", fill: crimson, tracking: 0.08em)[
        #section-num · #upper(section-label)
      ]
      #v(1.2mm)
      #text(size: 18pt, weight: "bold", fill: ink, tracking: -0.02em)[#title]
    ],
    text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[Bora Toker],
  )
  v(1.8mm)
  line(length: 100%, stroke: 0.9pt + ink)
  v(3mm)
}

// Helper: clean technical table (column-ruled 0.4pt, Carbon style)
#let tech-table(columns, align: left, headers, rows) = {
  table(
    columns: columns,
    align: align,
    stroke: (x, y) => (
      top: if y == 0 { 1.1pt + ink } else if y == 1 { 0.8pt + ink } else { 0.35pt + line-gray },
      bottom: if y == rows.len() { 1.1pt + ink } else { 0.35pt + line-gray },
      left: if x == 0 { none } else { 0.35pt + line-gray },
      right: none,
    ),
    inset: (x: 2.5mm, y: 1.55mm),
    fill: (x, y) => if y == 0 { surface } else { none },
    table.header(
      ..headers.map(h => text(size: 8pt, weight: "semibold", fill: ink)[#h]),
    ),
    ..rows.flatten(),
  )
}

// Helper: monospace code block
#let code-box(body) = {
  block(
    width: 100%,
    fill: surface,
    stroke: (left: 2pt + ink, rest: 0.4pt + line-gray),
    inset: (x: 3.5mm, y: 2.5mm),
  )[
    #set text(font: "IBM Plex Mono", size: 8pt, fill: ink)
    #body
  ]
}

// Helper: architecture node box
#let arch-node(title, sub, accent: false) = {
  box(
    width: 100%,
    stroke: if accent { 1.1pt + crimson } else { 0.8pt + ink },
    fill: if accent { crimson-soft } else { white },
    inset: (x: 3mm, y: 3.2mm),
  )[
    #align(center)[
      #text(font: "IBM Plex Mono", size: 8.2pt, weight: "semibold", fill: if accent { crimson } else { ink })[#title]
      #v(1mm)
      #text(size: 7.4pt, fill: muted)[#sub]
    ]
  ]
}

// ============================================================
// SLIDE 1: COVER
// ============================================================
#v(18mm)
#text(font: "IBM Plex Mono", size: 8.5pt, weight: "medium", fill: crimson, tracking: 0.1em)[
  EE 463 · INTRODUCTION TO ROBOTICS · IZTECH
]
#v(4mm)
#text(size: 31pt, weight: "bold", fill: ink, tracking: -0.025em)[
  ROS 2 Jazzy + Gazebo Cart-Pole
]
#v(1.5mm)
#text(size: 20pt, weight: "regular", fill: muted, tracking: -0.015em)[
  Model-Based Control vs. Reinforcement Learning Benchmark
]
#v(8mm)
#line(length: 100%, stroke: 1.2pt + ink)
#v(5mm)
#grid(
  columns: (1.2fr, 1fr, 1.4fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[PRESENTED BY]
    #v(1mm)
    #text(size: 10.5pt, weight: "semibold")[Bora Toker]
    #linebreak()
    #text(size: 8.5pt, fill: muted)[Electronics & Communication Eng.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[ENVIRONMENT]
    #v(1mm)
    #text(size: 10pt, weight: "medium")[Ubuntu 24.04 · ROS 2 Jazzy]
    #linebreak()
    #text(size: 8.5pt, fill: muted)[Gazebo Harmonic · CycloneDDS]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: subtle)[SOURCE CODE]
    #v(1mm)
    #text(font: "IBM Plex Mono", size: 8.5pt, weight: "medium")[github.com/bora-toker/ee463-ros2-rl]
    #linebreak()
    #text(size: 8.2pt, fill: muted)[Based on: Wiktor-99/reinforcement_learning_playground]
  ],
)

// ============================================================
// SLIDE 2: SYSTEM ARCHITECTURE
// ============================================================
#pagebreak()
#slide-header("01", "System Architecture", "Closed-Loop ROS 2 Jazzy and Gazebo Setup")

This project reproduces and extends an inverted pendulum (cart-pole) testbed in Gazebo Harmonic to compare classical and learning-based controllers over a real ROS 2 communication graph. Physical dynamics are defined in `cart_pole.urdf.xacro`.

#v(3mm)

// Architecture Diagram
#block(
  width: 100%,
  stroke: 0.5pt + line-gray,
  inset: (x: 4mm, y: 4mm),
  fill: surface,
)[
  #grid(
    columns: (1fr, 8mm, 0.9fr, 8mm, 1.05fr, 8mm, 0.95fr),
    align: horizon,
    arch-node("Gazebo Harmonic", "Physics engine & URDF\n(m_c, m_p, l, I_p)"),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[↔]],
    arch-node("ros_gz_bridge", "/joint_states\n/effort_cmd"),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[↔]],
    arch-node("Controller Node", "Pole Pl. / LQR\nPG / DQN / PPO", accent: true),
    align(center)[#text(font: "IBM Plex Mono", size: 11pt, fill: ink)[→]],
    arch-node("Disturbance Injector", "Test only: u_ctrl + u_dist\n(effort_cmd_ctrl)"),
  )
  #v(2.5mm)
  #align(center)[
    #box(stroke: (top: 0.5pt + muted), inset: (top: 1.5mm))[
      #text(font: "IBM Plex Mono", size: 7.5pt, fill: muted)[
        Reset Service: /restart_sim_service (std_srvs/srv/Empty)  ·  Observer: state_publisher (x, θ, dx/dt, dθ/dt)
      ]
    ]
  ]
]

#v(3.5mm)

#grid(
  columns: (1fr, 1fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[RUNTIME ENVIRONMENT (VMWARE)]
    #v(2mm)
    #tech-table(
      (1fr, 1.2fr),
      ([Component], [Specification]),
      (
        ([Operating System], [Ubuntu 24.04.5 LTS]),
        ([Resources], [4 vCPU · 7.7 GiB RAM]),
        ([Middleware], [`rmw_cyclonedds_cpp`]),
        ([Workspace], [7 ROS 2 packages (`colcon`)]),
      ),
    )
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[URDF PHYSICAL PARAMETERS]
    #v(2mm)
    #tech-table(
      (1fr, 1.2fr),
      ([Parameter], [Value]),
      (
        ([Cart / Pole Mass], [`m_c = 1.006 kg`, `m_p = 0.455 kg`]),
        ([Length / Inertia], [`l = 0.435 m`, `I_p = 0.0441 kg·m²`]),
        ([Joint Damping], [`0.05`]),
        ([Limits], [`x ∈ [-0.568, 0.775] m`, `θ ∈ ±1.4 rad`]),
      ),
    )
  ],
)

// ============================================================
// SLIDE 3: BUG FIXES & INFRASTRUCTURE
// ============================================================
#pagebreak()
#slide-header("02", "Infrastructure Fixes", "Issues Found and Resolved in the Baseline Repo")

The original `Wiktor-99` repository did not run cleanly on ROS 2 Jazzy or VMware. Three targeted fixes enabled deterministic simulation resets, non-blocking RL callbacks, and smooth 3D rendering.

#v(5mm)

#tech-table(
  (1.15fr, 1.4fr, 1.45fr),
  ([File / Layer], [Observed Issue], [Applied Fix]),
  (
    (
      [`simulation_control_node.cpp`],
      [Nested node inside constructor and uninitialized future caused a deadlock; `/restart_sim_service` was never registered.],
      [Moved `robot_description` subscription (`transient_local`) onto the main node, registered the service immediately, and used `std::this_thread::sleep_for`.],
    ),
    (
      [`cart_pole_learning_control_node.py`],
      [Blocking `wait_for_service()` inside timer callback starved `SingleThreadedExecutor` completely.],
      [Replaced blocking wait loop with non-blocking `service_is_ready()`. Added `.npz` weight save/load support for TF models.],
    ),
    (
      [`cart_pole.launch.py`],
      [Default `ogre2` engine rendered a flat grey viewport with heavy lag on VMware; GUI exited under rapid RL resets.],
      [Added `headless:=true` (`-s -r`) launch flag for fast training and `--render-engine ogre` for smooth GUI visualization.],
    ),
  ),
)

#v(6mm)

#block(
  width: 100%,
  stroke: (left: 2.5pt + ink),
  inset: (left: 4mm, top: 1mm, bottom: 1mm),
)[
  #text(size: 9pt, fill: ink)[
    #strong[Reproducibility:] Full VM provisioning and build steps are documented in `docs/VM_REPRODUCIBILITY_GUIDE.md`. The VM workspace (`~/ros2_ws`) holds no `.git` history; the Windows repository acts as the single source of truth.
  ]
]

// ============================================================
// SLIDE 4: CONTROLLERS
// ============================================================
#pagebreak()
#slide-header("03", "Controllers", "Five Evaluated Control Architectures")

Three control paradigms were benchmarked in Gazebo: linearized model-based feedback (Pole Placement and LQR), discrete-action TensorFlow RL (Policy Gradient and DQN), and a continuous-action PPO agent.

#v(2.5mm)

#tech-table(
  (1.25fr, 0.7fr, 0.65fr, 0.9fr, 1.5fr),
  ([Controller], [Origin], [Rate], [Action], [Architecture / Training Summary]),
  (
    (
      [Pole Placement],
      [Baseline],
      [`10 Hz`],
      [Cont. (no clamp)],
      [Fixed pole assignment on linearized dynamics (`linear_approximation_control_node`).],
    ),
    (
      [Policy Gradient],
      [Baseline\*],
      [`20 Hz`],
      [Discrete `±10 N`],
      [TF 4×256 `elu` + `sigmoid`; trained Sim-to-Gazebo for 45 iter × 15 episodes (`.npz` weights).],
    ),
    (
      [DQN],
      [Baseline\*],
      [`20 Hz`],
      [Discrete `±10 N`],
      [TF 4×32 `elu` + 2 outputs; trained for 180 episodes, best run 106 steps (`.npz` weights).],
    ),
    (
      [LQR],
      [#text(fill: crimson, weight: "semibold")[Added]],
      [`50 Hz`],
      [Cont. (no clamp)],
      [Infinite-horizon optimal gain; $Q = "diag"(10, 100, 1, 10)$, $R = 0.1$, $K = [-10.0, -92.7, -13.0, -23.9]$.],
    ),
    (
      [PPO RL],
      [#text(fill: crimson, weight: "semibold")[Added]],
      [`50 Hz`],
      [Cont. `±50 N`],
      [Stable-Baselines3 PPO; trained 100k steps in URDF-matched RK4 Euler-Lagrange env with `±8–18 N` impulses.],
    ),
  ),
)

#v(2mm)
#text(size: 7.3pt, fill: muted)[
  \*Original repository had no weight persistence; `mode` (`auto`/`eval`/`train`) parameter and `.npz` weight loading were added. A simple rule-based `cart_pole_basic_policy_node` is also included in the package.
]

#v(2.5mm)

#code-box[
  #strong[Sim-to-Gazebo Pipeline:] Because resetting Gazebo 100k times is slow and unstable, PPO was trained in a nonlinear Python Euler-Lagrange model matched to `cart_pole.urdf.xacro`, then deployed zero-shot (`ppo_cartpole.zip`) into live Gazebo at 50 Hz.
]

// ============================================================
// SLIDE 5: BENCHMARK PROTOCOL & TEST A
// ============================================================
#pagebreak()
#slide-header("04", "Protocol & Stability", "Fair Additive Benchmark and Zero-Force Test (Test A)")

#grid(
  columns: (0.95fr, 1.45fr),
  column-gutter: 6mm,
  align: horizon,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[TEST PROTOCOL]
    #v(2mm)
    Each controller is launched with `-r effort_cmd:=effort_cmd_ctrl`. The benchmark node sums the external disturbance synchronously:
    #v(2mm)
    #align(center)[
      $ u_"total" (t) = u_"ctrl" (t) + u_"dist" (t) $
    ]
    #v(2mm)
    After warmup (`ctrl_u_received`), `/restart_sim_service` resets the cart-pole so every trial starts strictly at $t = 0, x = 0, theta = 0$.
    #v(2.5mm)
    #tech-table(
      (0.8fr, 1.4fr),
      ([Rule], [Definition]),
      (
        ([Repeats], [$N = 3$ independent runs (`mean ± std`)]),
        ([Test B], [$12 "N" times 0.15 "s" = 1.8 "N"dot"s"$ impulse]),
        ([Test C], [$5$–$30 "N"$ sweep at $0.15 "s"$ duration]),
        ([FAIL], [$|theta| >= 1.35 "rad"$ flagged independently of reset]),
      ),
    )
  ],
  [
    #image("../results/testA_stability.png", width: 100%)
    #v(1mm)
    #align(center)[
      #text(size: 7.5pt, fill: muted)[Figure 1: Test A (`0 N`, 4 s) — Four controllers stayed upright; DQN failed to hold equilibrium.]
    ]
  ],
)

// ============================================================
// SLIDE 6: TEST B (12 N DISTURBANCE)
// ============================================================
#pagebreak()
#slide-header("05", "Disturbance Rejection", "Test B — Additive 12 N × 0.15 s Impulse Response")

#align(center)[
  #image("../results/testB_disturbance_12N.png", height: 66%)
]
#v(1mm)
#grid(
  columns: (1fr, 1fr, 1fr),
  column-gutter: 5mm,
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: crimson)[POLE PLACEMENT (10 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 recovered; peak angle `11.56°`, rail drift `0.540 m`, settling `2.11 s`.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: ink)[LQR (50 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 recovered; lowest control energy `27.40 N²·s`, peak angle `4.77°`.]
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.5pt, fill: ink)[PPO RL (50 Hz)]
    #linebreak()
    #text(size: 8pt, fill: muted)[3/3 recovered; tightest peak angle `1.29°` and settling `0.03 s`.]
  ],
)

// ============================================================
// SLIDE 7: TEST C & SUMMARY TABLE
// ============================================================
#pagebreak()
#slide-header("06", "Disturbance Limit", "Test C (5–30 N) and Verified Summary Metrics")

#align(center)[
  #image("../results/testC_max_disturbance.png", height: 36%)
]

#v(2mm)

#tech-table(
  (1.5fr, 0.55fr, 0.65fr, 0.9fr, 0.9fr, 0.85fr, 0.9fr, 0.65fr),
  align: (left, center, center, right, right, right, right, center),
  ([Controller], [Test A], [Test B], [Peak $|theta|$ (°)], [Peak $|x|$ (m)], [$t_s$ (s)], [Energy (N²·s)], [Test C]),
  (
    (
      [Pole Placement (10 Hz)],
      [PASS],
      [3/3],
      [`11.56 ± 0.23`],
      [`0.540 ± 0.016`],
      [`2.11 ± 0.02`],
      [`40.91 ± 2.12`],
      [`10 N`],
    ),
    (
      [Policy Gradient (20 Hz)],
      [PASS],
      [#text(fill: crimson)[0/3]],
      [—],
      [—],
      [—],
      [—],
      [`0 N`],
    ),
    (
      [DQN (20 Hz)],
      [#text(fill: crimson)[FAIL]],
      [#text(fill: crimson)[0/3]],
      [—],
      [—],
      [—],
      [—],
      [`0 N`],
    ),
    (
      [LQR (50 Hz)],
      [PASS],
      [3/3],
      [`4.77 ± 0.05`],
      [`0.139 ± 0.001`],
      [`1.25 ± 0.02`],
      [#strong[`27.40 ± 0.44`]],
      [`30 N+`],
    ),
    (
      [PPO RL (50 Hz)],
      [PASS],
      [3/3],
      [#strong[`1.29 ± 0.02`]],
      [#strong[`0.025 ± 0.001`]],
      [#strong[`0.03 ± 0.00`]],
      [`29.26 ± 1.44`],
      [`30 N+`],
    ),
  ),
)

#v(2.5mm)
#text(size: 7.5pt, fill: muted)[
  Source: `results/benchmark_v2_summary.csv` · Values reported as mean ± standard deviation over 3 trials. Impulse duration is fixed at `0.15 s` in Test B and Test C. `30 N+` denotes survival at the `30 N` sweep ceiling.
]

// ============================================================
// SLIDE 8: CONCLUSIONS & LIVE DEMO
// ============================================================
#pagebreak()
#slide-header("07", "Conclusions & Demo", "Key Takeaways and Live Gazebo Commands")

#grid(
  columns: (1.05fr, 1.15fr),
  column-gutter: 8mm,
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[ENGINEERING TAKEAWAYS]
    #v(2.5mm)
    #strong[1. Energy Efficiency:] LQR (`50 Hz`) achieved the lowest control effort (`27.40 N²·s`). Explicit `Q` and `R` weights provide analytically predictable, smooth recovery.
    #v(3mm)
    #strong[2. Disturbance Robustness:] PPO RL (`50 Hz`), trained with random `±8–18 N` pushes, constrained the pole to `1.29°` and settled in `0.03 s` at roughly `6.8%` higher control energy (`29.26 N²·s`).
    #v(3mm)
    #strong[3. Discrete RL Limit:] Baseline PG and DQN run at `20 Hz` with discrete `±10 N` actions. Because the `12 N` impulse exceeds their actuator limit, both failed under disturbance.
  ],
  [
    #text(font: "IBM Plex Mono", size: 7.8pt, weight: "semibold", fill: ink)[LIVE DEMO COMMANDS]
    #v(2.5mm)
    #code-box[
      #text(fill: muted)[\# 1. Gazebo GUI + Bridge + Reset Service] \
      ros2 launch cart_pole_bringup cart_pole.launch.py \
      \
      #text(fill: muted)[\# 2. LQR controller] \
      ros2 run cart_pole_model_based_controller lqr_control_node \
      \
      #text(fill: muted)[\# 3. PPO RL controller] \
      ros2 run cart_pole_reinforcement_learning cart_pole_ppo_node \
      \
      #text(fill: muted)[\# 4. Reset simulation] \
      ros2 service call /restart_sim_service std_srvs/srv/Empty
    ]
    #v(3mm)
    #text(size: 8.2pt, fill: muted)[
      During the live demo, lateral forces are applied directly through Gazebo's #strong[Apply Force and Torque] plugin to compare LQR and PPO recovery interactively.
    ]
  ],
)

#v(8mm)
#line(length: 100%, stroke: 0.6pt + line-gray)
#v(2.5mm)
#grid(
  columns: (1fr, auto),
  text(font: "IBM Plex Mono", size: 7.8pt, fill: muted)[Repository: github.com/bora-toker/ee463-ros2-rl (branch: jazzy)],
  text(font: "IBM Plex Mono", size: 7.8pt, fill: ink)[Thank you — Questions?],
)
