"""Feed-forward throttle measured on the stock Monza Tesla."""

from bisect import bisect_right
import json
import math
import os
from pathlib import Path


CALIBRATION_PATH = Path(__file__).with_name("throttle_hold.json")
SPEED_CONTROL_BAND_KMH = 2.4
FAST_FULL_THROTTLE_GAP_KMH = 0.8


class HoldThrottle:
    def __init__(self, points, preview_ticks=0):
        self.speeds, self.pedals = zip(*points)
        self.preview_ticks = preview_ticks

    @classmethod
    def for_race(cls, mode):
        if mode not in {"baseline", "drag", "drag_fast", "aero"}:
            raise ValueError("ROAR_THROTTLE_MODE must be baseline, drag, drag_fast, or aero")
        if mode == "baseline":
            print("THROTTLE: original controller", flush=True)
            return None
        try:
            data = json.loads(CALIBRATION_PATH.read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise FileNotFoundError(f"Stock drag compensation needs {CALIBRATION_PATH}") from None
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid calibration in {CALIBRATION_PATH}: {exc}") from exc

        try:
            if (data["vehicle"] != "vehicle.tesla.model3" or data["map"].lower() != "monza"
                    or data["server_version"].split("-")[0] != "0.9.12"
                    or data["point_columns"] != ["speed_kmh", "throttle_0_to_1"]):
                raise ValueError("expected a stock Monza Tesla calibration")
            points = sorted((float(speed), float(pedal)) for speed, pedal in data["points"])
            if (len(points) < 2
                    or any(not math.isfinite(speed) or speed <= 0 or not 0 <= pedal <= 1
                           for speed, pedal in points)
                    or any(left[0] == right[0] for left, right in zip(points, points[1:]))):
                raise ValueError("expected two or more distinct, valid speed and throttle pairs")
        except (KeyError, AttributeError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid calibration in {CALIBRATION_PATH}: {exc}") from exc

        preview_ticks = 0
        if mode == "drag_fast":
            preview_ticks = int(os.environ.get("ROAR_DRAG_PREVIEW_TICKS", "1"))
            if not 1 <= preview_ticks <= 6:
                raise ValueError("ROAR_DRAG_PREVIEW_TICKS must be an integer from 1 to 6")
        print(f"THROTTLE: {mode}, measured drag compensation from "
              f"{points[0][0]:.0f} to {points[-1][0]:.0f} km/h", flush=True)
        return cls(points, preview_ticks)

    def command(self, current_kmh, target_kmh, previous_target_kmh, speed_change_kmh=0.0):
        """Use measured holding pedal as the limit stabilizes or opens up."""
        gap = target_kmh - current_kmh
        if (previous_target_kmh is None or previous_target_kmh > target_kmh
                or not 0 <= gap < SPEED_CONTROL_BAND_KMH
                or not self.speeds[0] <= target_kmh <= self.speeds[-1]):
            return None

        hold = self.holding_pedal(target_kmh)
        # Look one tick ahead on corner exit so an opening speed limit does
        # not hold the car at the previous corner's near-steady pedal.
        projected_gap = gap + (target_kmh - previous_target_kmh)
        if self.preview_ticks:
            projected_gap = gap + self.preview_ticks * (target_kmh - previous_target_kmh
                                                        - min(0.0, speed_change_kmh))
        band = FAST_FULL_THROTTLE_GAP_KMH if self.preview_ticks else SPEED_CONTROL_BAND_KMH
        return hold + (1.0 - hold) * min(1.0, projected_gap / band)

    def light_brake_handoff(self, current_kmh, target_kmh, previous_target_kmh, speed_change_kmh):
        """Release light braking when existing deceleration will undershoot."""
        if (not self.preview_ticks or speed_change_kmh > -0.75 or previous_target_kmh is None
                or previous_target_kmh > target_kmh
                or not self.speeds[0] <= target_kmh <= self.speeds[-1]):
            return None
        projected_gap = target_kmh - current_kmh + self.preview_ticks * (
            target_kmh - previous_target_kmh - speed_change_kmh
        )
        if projected_gap <= 0.0:
            return None
        hold = self.holding_pedal(target_kmh)
        return hold + (1.0 - hold) * min(1.0, projected_gap / FAST_FULL_THROTTLE_GAP_KMH)

    def holding_pedal(self, target_kmh):
        right = min(bisect_right(self.speeds, target_kmh), len(self.speeds) - 1)
        low, high = self.speeds[right - 1:right + 1]
        low_pedal, high_pedal = self.pedals[right - 1:right + 1]
        return low_pedal + (high_pedal - low_pedal) * (target_kmh - low) / (high - low)
