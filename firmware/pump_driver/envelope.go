// Soft-PWM motion envelope for the PM linear well pump.
package main

// Timing / motion target (see electronics schematic + CAD stroke).
const (
	freqHz       = 6.0
	cycleMs      = 1000.0 / freqHz // ~166.7 ms
	upFraction   = 0.55
	downFraction = 1.0 - upFraction

	pwmCarrierHz = 16000

	// Current command peaks (amps). Open-loop duty is scaled from these.
	iPeakUpA    = 3.3 // DRV8871 chop ≈ 3.3A with R_ILIM=2R0
	iPeakDownA  = 2.0
	iSoftLandA  = 0.7
	iStallA     = 3.8

	rampUpFrac   = 0.22
	holdFrac     = 0.46
	rampDownFrac = 0.22
)

type halfStroke uint8

const (
	halfUp halfStroke = iota
	halfDown
)

func smoothstep(x float32) float32 {
	if x < 0 {
		return 0
	}
	if x > 1 {
		return 1
	}
	return x * x * (3 - 2*x)
}

// envelope returns force scale 0..1 and a phase tag for one half-stroke.
func envelope(u float32) (scale float32, phase string) {
	a := float32(rampUpFrac)
	b := a + float32(holdFrac)
	c := b + float32(rampDownFrac)
	switch {
	case u < a:
		return smoothstep(u / a), "accel"
	case u < b:
		return 1, "cruise"
	case u < c:
		return 1 - smoothstep((u-b)/float32(rampDownFrac)), "decel"
	default:
		return 0.15, "dwell"
	}
}

func commandedCurrent(half halfStroke, u float32) (iCmd float32, phase string) {
	scale, phase := envelope(u)
	peak := float32(iPeakUpA)
	if half == halfDown {
		peak = iPeakDownA
	}
	if phase == "dwell" {
		return float32(iSoftLandA) * scale / 0.15, phase
	}
	return peak * scale, phase
}

// signedDuty maps commanded current to -1..+1 bridge duty.
// Positive = upstroke (IN1 PWM), negative = downstroke (IN2 PWM).
func signedDuty(iCmd float32, half halfStroke) float32 {
	peak := float32(iPeakUpA)
	if half == halfDown {
		peak = iPeakDownA
	}
	d := iCmd / peak
	if d < 0 {
		d = 0
	}
	if d > 1 {
		d = 1
	}
	if half == halfDown {
		return -d
	}
	return d
}

func cyclePhase(tMs float32) (half halfStroke, u float32) {
	upMs := float32(cycleMs * upFraction)
	if tMs < upMs {
		return halfUp, tMs / upMs
	}
	downMs := float32(cycleMs * downFraction)
	return halfDown, (tMs - upMs) / downMs
}
