// Sand well pump surface driver — TinyGo firmware for Raspberry Pi Pico.
//
// Wiring (see electronics/surface_driver):
//
//	GP0  → DRV8871 IN1
//	GP1  → DRV8871 IN2
//	GP14 ← RUN switch to GND (pull-up, active low)
//	GP15 → status LED via 330R to GND
//	GP26 ← ISENSE (ILIM node via 10k/10k divider)
package main

import (
	"machine"
	"time"
)

func main() {
	machine.InitADC()
	adcSense.Configure(machine.ADCConfig{})

	b, err := newBridge()
	if err != nil {
		// Blink forever on init failure
		pinLED.Configure(machine.PinConfig{Mode: machine.PinOutput})
		for {
			pinLED.High()
			time.Sleep(100 * time.Millisecond)
			pinLED.Low()
			time.Sleep(100 * time.Millisecond)
		}
	}

	const dtMs = 0.5
	var tMs float32
	var cycle uint32
	fault := false

	for {
		if fault {
			b.coast()
			setLED(true)
			time.Sleep(50 * time.Millisecond)
			setLED(false)
			time.Sleep(50 * time.Millisecond)
			// Clear fault by releasing and re-pressing RUN
			if !runEnabled() {
				fault = false
			}
			continue
		}

		if !runEnabled() {
			b.coast()
			setLED(false)
			tMs = 0
			time.Sleep(10 * time.Millisecond)
			continue
		}

		half, u := cyclePhase(tMs)
		iCmd, phase := commandedCurrent(half, u)
		iSense := readCurrentA()

		if iSense > iStallA {
			fault = true
			b.coast()
			continue
		}

		// Soft end-of-stroke: current climb while still commanding cruise/decel.
		if (phase == "cruise" || phase == "decel") && iSense > 0.92*peakFor(half) {
			iCmd = iSoftLandA
		}

		duty := signedDuty(iCmd, half)
		b.setSignedDuty(duty)

		// LED follows upstroke so you can see ~6 Hz activity
		setLED(half == halfUp && duty > 0.05)

		tMs += dtMs
		if tMs >= float32(cycleMs) {
			tMs -= float32(cycleMs)
			cycle++
		}
		time.Sleep(time.Duration(dtMs * float32(time.Millisecond)))
	}
}

func peakFor(half halfStroke) float32 {
	if half == halfDown {
		return iPeakDownA
	}
	return iPeakUpA
}
