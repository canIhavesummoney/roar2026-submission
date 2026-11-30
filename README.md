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

