package main

import (
	"machine"
	"time"
)

// H-bridge pin map (matches electronics/surface_driver schematic notes).
var (
	pinIN1   = machine.GPIO0           // DRV8871 IN1 — upstroke PWM (PWM0 A)
	pinIN2   = machine.GPIO1           // DRV8871 IN2 — downstroke PWM (PWM0 B)
	pinLED   = machine.GPIO15          // status LED
	pinRUN   = machine.GPIO14          // RUN switch to GND (active low)
	adcSense = machine.ADC{Pin: machine.ADC0} // GP26
)

type bridge struct {
	chIN1 uint8
	chIN2 uint8
}

func newBridge() (*bridge, error) {
	pinLED.Configure(machine.PinConfig{Mode: machine.PinOutput})
	pinRUN.Configure(machine.PinConfig{Mode: machine.PinInputPullup})

	period := uint64(time.Second / pwmCarrierHz)
	if err := machine.PWM0.Configure(machine.PWMConfig{Period: period}); err != nil {
		return nil, err
	}
	ch1, err := machine.PWM0.Channel(pinIN1)
	if err != nil {
		return nil, err
	}
	ch2, err := machine.PWM0.Channel(pinIN2)
	if err != nil {
		return nil, err
	}

	b := &bridge{chIN1: ch1, chIN2: ch2}
	b.coast()
	return b, nil
}

func (b *bridge) coast() {
	machine.PWM0.Set(b.chIN1, 0)
	machine.PWM0.Set(b.chIN2, 0)
}

func (b *bridge) setSignedDuty(duty float32) {
	top := machine.PWM0.Top()
	if duty > 1 {
		duty = 1
	}
	if duty < -1 {
		duty = -1
	}
	if duty > 0.02 {
		machine.PWM0.Set(b.chIN1, uint32(float32(top)*duty))
		machine.PWM0.Set(b.chIN2, 0)
		return
	}
	if duty < -0.02 {
		machine.PWM0.Set(b.chIN1, 0)
		machine.PWM0.Set(b.chIN2, uint32(float32(top)*(-duty)))
		return
	}
	b.coast()
}

func readCurrentA() float32 {
	raw := adcSense.Get()
	vAdc := float32(raw) * 3.3 / 65535.0
	vIlim := vAdc * 2.0 // 10k/10k divider
	return vIlim / 2.0  // R_ILIM = 2Ω
}

func runEnabled() bool {
	return !pinRUN.Get()
}

func setLED(on bool) {
	pinLED.Set(on)
}
