"""
Soft-PWM drive reference for the 12V PM linear sand-well pump.

Hardware assumption
-------------------
- Two counter-wound coils in series (Coil A +, Coil B -), 2 wires down the well
- Surface H-bridge across those 2 wires (DRV8871 / TB6612 / discrete FETs)
- MCU with PWM (~10-20 kHz) + ADC current sense on the bridge low-side shunt
- No downhole position sensor; end-of-stroke from current / back-EMF clues

Motion target
-------------
- Stroke: 38 mm
- Frequency: ~6.0 Hz  (~167 ms full cycle) for ~1 GPM at ~88% volumetric efficiency
- Upstroke lifts against ~13-20 psi; downstroke is mostly springless magnetic return + refill
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterable, List, Tuple


# ---------------------------------------------------------------------------
# Tunable operating point
# ---------------------------------------------------------------------------
STROKE_MM = 38.0
FREQ_HZ = 6.0
CYCLE_MS = 1000.0 / FREQ_HZ  # ~166.7 ms

# Asymmetric split: more time/force on lift under head pressure
UP_FRACTION = 0.55  # 55% of cycle = upstroke
DOWN_FRACTION = 1.0 - UP_FRACTION

PWM_CARRIER_HZ = 16000  # above hearing; coil inductance smooths current
SUPPLY_V = 12.0

# Current limits (start conservative; raise after measuring coil R and force)
I_PEAK_UP_A = 4.5  # against 30 ft head + seal drag
I_PEAK_DOWN_A = 2.5  # refill / return — less force needed
I_SOFT_LAND_A = 0.8  # hold near bumper without hammering
I_STALL_A = 5.5  # hard current clamp / fault

# Soft edges as fraction of each half-stroke
RAMP_UP_FRAC = 0.22  # accelerate
HOLD_FRAC = 0.46  # cruise
RAMP_DOWN_FRAC = 0.22  # decelerate into bumper
# remaining ~0.10 = brief dwell / coast at end


class Half(Enum):
    UP = auto()  # +12V polarity → plunger toward outlet (pumping)
    DOWN = auto()  # -12V polarity → plunger toward inlet (refill)


@dataclass
class DriveSample:
    t_ms: float
    half: Half
    duty: float  # 0..1, signed: + = UP polarity, - = DOWN polarity
    i_cmd_a: float
    note: str = ""


def _smoothstep(x: float) -> float:
    """C1-continuous 0..1 ease (softer than linear ramp)."""
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _half_envelope(u: float) -> Tuple[float, str]:
    """
    Normalized position in one half-stroke u in [0, 1] → force scale 0..1 and phase label.

    Profile: soft accelerate → hold → soft decelerate → low dwell.
    """
    a = RAMP_UP_FRAC
    b = a + HOLD_FRAC
    c = b + RAMP_DOWN_FRAC
    if u < a:
        return _smoothstep(u / a), "accel"
    if u < b:
        return 1.0, "cruise"
    if u < c:
        return 1.0 - _smoothstep((u - b) / RAMP_DOWN_FRAC), "decel"
    return 0.15, "dwell"  # soft land / wait for valve settle


def commanded_current(half: Half, u: float) -> Tuple[float, str]:
    scale, phase = _half_envelope(u)
    peak = I_PEAK_UP_A if half is Half.UP else I_PEAK_DOWN_A
    if phase == "dwell":
        return I_SOFT_LAND_A * scale / 0.15, phase
    return peak * scale, phase


def signed_duty_from_current(i_cmd_a: float, half: Half, i_sense_a: float | None = None) -> float:
    """
    Very simple current → duty map.

    Open-loop: duty ≈ I_cmd / I_peak_ref (clip).
    Closed-loop: caller passes measured current and this becomes a P term seed.
    """
    peak = I_PEAK_UP_A if half is Half.UP else I_PEAK_DOWN_A
    if i_sense_a is None:
        duty = max(0.0, min(1.0, abs(i_cmd_a) / peak))
    else:
        err = abs(i_cmd_a) - abs(i_sense_a)
        duty = max(0.0, min(1.0, (abs(i_cmd_a) + 1.2 * err) / peak))
    return duty if half is Half.UP else -duty


def generate_cycle(dt_ms: float = 0.5) -> List[DriveSample]:
    """One full pump cycle of soft-PWM current / duty commands."""
    up_ms = CYCLE_MS * UP_FRACTION
    down_ms = CYCLE_MS * DOWN_FRACTION
    samples: List[DriveSample] = []
    t = 0.0
    while t < CYCLE_MS - 1e-9:
        if t < up_ms:
            half = Half.UP
            u = t / up_ms
        else:
            half = Half.DOWN
            u = (t - up_ms) / down_ms
        i_cmd, phase = commanded_current(half, u)
        duty = signed_duty_from_current(i_cmd, half)
        samples.append(DriveSample(t_ms=t, half=half, duty=duty, i_cmd_a=i_cmd, note=phase))
        t += dt_ms
    return samples


# ---------------------------------------------------------------------------
# Firmware-shaped state machine (pseudocode-grade, ready to port to MCU C++)
# ---------------------------------------------------------------------------
class PumpDriver:
    """
    Call tick() every PWM period or every 0.5 ms from a timer ISR / superloop.

    Bridge API expected:
      set_pwm(signed_duty: float)  # +1 = full UP, -1 = full DOWN, 0 = coast/brake
      read_current_a() -> float
    """

    def __init__(self) -> None:
        self.enabled = False
        self.t_ms = 0.0
        self.fault = False
        self.cycle = 0

    def start(self) -> None:
        self.enabled = True
        self.t_ms = 0.0
        self.fault = False

    def stop(self) -> None:
        self.enabled = False

    def tick(self, dt_ms: float, i_sense_a: float) -> DriveSample:
        if not self.enabled or self.fault:
            return DriveSample(self.t_ms, Half.UP, 0.0, 0.0, "off")

        if abs(i_sense_a) > I_STALL_A:
            # True hard stall / short — coast and latch fault
            self.fault = True
            return DriveSample(self.t_ms, Half.UP, 0.0, 0.0, "FAULT_OVERCURRENT")

        up_ms = CYCLE_MS * UP_FRACTION
        if self.t_ms < up_ms:
            half = Half.UP
            u = self.t_ms / up_ms
        else:
            half = Half.DOWN
            u = (self.t_ms - up_ms) / (CYCLE_MS * DOWN_FRACTION)

        i_cmd, phase = commanded_current(half, u)

        # Soft end-of-stroke assist: if current rises sharply while duty is high
        # during late cruise/decel, treat as bumper contact and fold into dwell.
        if phase in ("cruise", "decel") and abs(i_sense_a) > 0.92 * (
            I_PEAK_UP_A if half is Half.UP else I_PEAK_DOWN_A
        ):
            i_cmd = I_SOFT_LAND_A
            phase = "eos_soft"

        duty = signed_duty_from_current(i_cmd, half, i_sense_a=i_sense_a)
        sample = DriveSample(self.t_ms, half, duty, i_cmd, phase)

        self.t_ms += dt_ms
        if self.t_ms >= CYCLE_MS:
            self.t_ms -= CYCLE_MS
            self.cycle += 1
        return sample


def ascii_plot(samples: Iterable[DriveSample], width: int = 56) -> str:
    """Tiny terminal plot of signed duty over one cycle."""
    rows = []
    for s in samples:
        mid = width // 2
        mag = int(abs(s.duty) * (mid - 1))
        if s.duty >= 0:
            line = " " * mid + "|" + "#" * mag
        else:
            line = " " * (mid - mag) + "#" * mag + "|"
        rows.append(f"{s.t_ms:6.1f} ms  {line}  {s.note}")
    return "\n".join(rows)


if __name__ == "__main__":
    print(f"cycle={CYCLE_MS:.1f} ms  up={CYCLE_MS * UP_FRACTION:.1f} ms  "
          f"down={CYCLE_MS * DOWN_FRACTION:.1f} ms  carrier={PWM_CARRIER_HZ} Hz")
    seq = generate_cycle(dt_ms=4.0)
    print(ascii_plot(seq))
