"""Predict braking distance with the stock Monza Tesla's measured air drag."""

from dataclasses import dataclass
import math
import os


# Fitted from 15 paired coast tests at 80-220 km/h on CARLA 0.9.12
# Monza. The trials used drag coefficients of 0.150 and 0.120.
# This is acceleration per speed squared, with speed in m/s.
STOCK_AERO_LOSS_PER_M = 0.0001246001
KMH_PER_MPS = 3.6


@dataclass(frozen=True)
class AerodynamicBrakingModel:
    reference_speed_kmh: float

    @classmethod
    def for_race(cls, mode):
        if mode != "aero":
            return None
        reference_speed = float(os.environ.get("ROAR_AERO_REFERENCE_KMH", "220"))
        if not 80 <= reference_speed <= 220:
            raise ValueError("ROAR_AERO_REFERENCE_KMH must be between 80 and 220")
        print(f"AERO: stock drag model, braking matched at {reference_speed:g} km/h", flush=True)
        return cls(reference_speed)

    def approach_speed(self, distance_m, end_speed_kmh, effective_brake_mps2):
        """Integrate backward from a terminal speed under braking and drag."""
        if distance_m <= 0:
            return end_speed_kmh

        k = STOCK_AERO_LOSS_PER_M
        reference_mps = self.reference_speed_kmh / KMH_PER_MPS
        # The inherited braking envelope was tuned on a car with drag.
        # Remove the drag at the reference speed before adding k*v^2.
        remaining_brake = effective_brake_mps2 - k * reference_mps**2
        speed_sq = (end_speed_kmh / KMH_PER_MPS)**2
        speed_sq += (speed_sq + remaining_brake / k) * math.expm1(2 * k * distance_m)
        return KMH_PER_MPS * math.sqrt(speed_sq)
