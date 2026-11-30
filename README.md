# ROAR Competition — Monza, Tesla Model 3

## Fall 2026 aero revision

The 220 km/h aero setup runs by default on stock CARLA physics. It uses a
measured throttle table and a speed-dependent drag model to predict braking
for corners. In instrumented local tests, it finished three laps in
**319.60 s** three times with zero major collisions. The same throttle table
with the previous braking model finished in **319.65 s** in two instrumented
runs. Two standard runner launches for that revision finished in **319.65 s**
and **319.70 s**, with zero major collisions.

See [instruction.txt](instruction.txt) for setup and launch.

This revision builds on [HKIS Racing's Summer 2026 entry](https://github.com/micahc123/roar2026),
which credits [University High School's controller](https://github.com/MightyMark3/ROAR_1_S25).
The inherited entry supplies the steering, racing line, and base controller.
This revision adds the measured throttle calibration and aerodynamic braking model.

## Original HKIS Racing entry

**319.70 s** over three laps, zero collisions, in CARLA 0.9.12.

| | 3-lap time |
|---|---|
| reference run (`advay_ref` telemetry) | 321.70 s |
| **base this entry was built on, as given** | **321.25 s** |
| after per-section grip tuning | 320.30 s |
| **this entry** | **319.70 s** |

---

## Attribution — please read

This entry is **derived from the publicly available
[MightyMark3/ROAR_1_S25](https://github.com/MightyMark3/ROAR_1_S25)**
(University High School — 2nd place Spring 2025, 1st place Fall 2025). That
repository is the starting point for `submission.py`, `ThrottleController.py`,
`LateralController.py`, `SectionStats.py`, `SpeedData.py` and the racing line in
`WaypointLine.py`. It carries no licence file, so all rights remain with its
authors; it is used here with credit and no claim of original authorship over
that code.

Measured on this machine, that base runs **321.25 s**. The work in this
repository takes it to **319.70 s**. What is actually mine is described below
and logged in full in [`competition_code/TUNING.md`](competition_code/TUNING.md),
including the ideas that failed.

`competition_runner.py` and `infrastructure.py` are the competition-supplied
files and are **byte-identical to the official starter repository** (verified by
hash) — they have not been modified.

---

## What was changed

### 1. Per-section grip

`ThrottleController.get_target_speed` sets corner speed as `sqrt(mu·g·R)`. Each
of the ten sections was probed individually against a live server — a global
increase of even +2 % is an instant DNF, because sections 2 and 6 sit exactly on
their limit while the other eight still have room.

Largest single gain: section 4 at 2.85 → 3.14 (−0.50 s), which DNFs at 3.17.

### 2. Late-apex racing line — the change that mattered

Corner speed is capped by grip, so the only way left to go faster through a
corner is to **open its radius**. `ROAR_WIDEN` in `WaypointLine.py` shifts a
window of the line sideways along the local left-normal, using a raised-cosine
profile that is zero at both ends of the window so the line stays continuous and
the pure-pursuit controller never sees a step.

Four corners are opened by a wide-entry / tight-apex shape:

| section | entry | apex | radius |
|---|---|---|---|
| 2 | +0.9 m | −0.9 m | 54.5 → 63.6 m |
| 1 | −0.5 m | +0.5 m | 37.4 → 41 m |
| 6 | +0.5 m | −0.5 m | 65.0 → 73 m |
| 3 | +0.3 m | −0.3 m | 50.0 → 55 m |

**Only the apex may move.** The first attempt used a full
outside-inside-outside shape and crashed at the corner *exit*; shifting the exit
in either direction fails. Dropping the exit lobe costs no radius at all,
because the apex sets the minimum.

**Magnitude is per-corner and the window is narrow.** Section 2 works at 0.9 m
and collides at 1.2 m. Sections 1, 3 and 6 were each written off after one probe
at 0.9 m — all three came good at 0.5 m or 0.3 m. A failed magnitude says
nothing about the corner, only about that magnitude.

### 3. Section 2's grip, unpinned by the new line

Section 2's `mu` was pinned at 3.35 and documented as "at its limit". That was
true — *of the old line*. Opening the corner by 17 % moved the constraint along
with the radius, exactly as `sqrt(mu·g·R)` predicts, and 3.45 now runs clean
where it used to DNF. The same trick does **not** repeat on sections 1, 3 and 6,
whose radii grew only ~9 %: the effect scales with the radius change.

---

## Method

Everything was measured against a live CARLA server; the offline tools exist to
avoid *wasting* those runs, not to replace them.

- [`analysis/section_radius.py`](analysis/section_radius.py) — radius profile per
  section. Shows every section is a straight plus a single corner, which is why
  `mu` only ever acts over ~150 m of each one.
- [`analysis/line_room.py`](analysis/line_room.py) — compares this line against
  recorded reference telemetry **per side**, to find width the car has already
  been driven over. (A path 3 m left and one 3 m right share no width, so a
  naive `max(|offset|)` invents room that is not there.)
- [`analysis/crash_atlas.py`](analysis/crash_atlas.py) — builds an empirical
  track boundary from every collision ever logged. **Respawn loops must be
  filtered first**: a crash-looping run respawns and re-crashes at the spawn
  point, so ~90 % of raw hits are one failure re-stamped in the same place.
  Unfiltered, the data claims section 0 causes 87 % of all crashes, which is
  pure artifact.

Direction and magnitude were always settled offline by computing the resulting
Menger radius before spending a seven-minute run on them. That is how the entry
avoided burning runs discovering that entry-displacement alone gives +0.0 %.

---

## Things that did not work

Recorded because a negative result measured is worth more than an idea untested.
Full detail in [`TUNING.md`](competition_code/TUNING.md).

- **Braking shape.** Halving the light-brake value produced *identical*
  section-by-section tick counts — that branch effectively never fires. The
  controller is already saturated bang-bang.
- **Braking later.** Every increase DNFs; the default already implies ~32 m/s²
  against a measured capability of 16–19.
- **The hairpin** (radius 20.8 m, 72 km/h, the slowest point on the track).
  1.2 m of line shift buys 1.3 % — it is slow because the *track* is tight
  there, not because the line is wrong.
- **Sections 7 and 8 have never crashed** across 95 logged runs, and carry the
  lowest grip on the track. Pushed to `mu` 4.4 (+48 %), every run was clean and
  every run was the same speed. They are not the constraint in either direction:
  "never crashes" means never binding, not free speed.
- **The standing start.** Lap 1 loses 5.75 s to the launch, so capping throttle
  off the line looked promising. It made lap 1 monotonically *worse* — there is
  no recoverable wheelspin in this vehicle model.

---

## Running it

```bash
# with a CARLA 0.9.12 server on the Monza map at 127.0.0.1:2000
cd competition_code
python competition_runner.py
```

A live lap timer prints once a second (lap, total, section, speed):

```
RACE  lap 2   34.20s | total  145.55s | sec 5 |  238.4 km/h ########################
RACE  >>> LAP 2 COMPLETE:  104.40 s   (total  214.75 s)
```

Filter it with `| grep RACE` — the runner prints a line every tick.

## Reproducibility

Times vary run to run by ~0.2 s, and a major collision respawns to the lap start
and costs a whole lap — so every configuration here was judged on its **worst**
run, not its best. Close other applications before a scored run: CPU contention
from a game running in the background produced six consecutive DNFs during
testing and nearly caused a good configuration to be discarded.
