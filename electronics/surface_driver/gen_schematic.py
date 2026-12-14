#!/usr/bin/env python3
"""Generate the surface_driver KiCad schematic (KiCad 8/9/10 S-expression)."""

from __future__ import annotations

import uuid
from pathlib import Path

OUT = Path(__file__).resolve().parent / "surface_driver.kicad_sch"


def uid() -> str:
    return str(uuid.uuid4())


def prop(name: str, value: str, x: float, y: float, hide: bool = False) -> str:
    hide_s = "\n\t\t\t(hide yes)" if hide else ""
    return f"""\t\t(property "{name}" "{value}"
\t\t\t(at {x:.2f} {y:.2f} 0)
\t\t\t(effects
\t\t\t\t(font
\t\t\t\t\t(size 1.27 1.27)
\t\t\t\t){hide_s}
\t\t\t)
\t\t)"""


def main() -> None:
    # Pre-allocate UUIDs so regenerating keeps stable refs if we pin them later
    parts = {
        "pico": uid(),
        "drv": uid(),
        "jpwr": uid(),
        "jpump": uid(),
        "fuse": uid(),
        "c_bulk": uid(),
        "c_cer": uid(),
        "c_pico": uid(),
        "r_ilim": uid(),
        "r_div_hi": uid(),
        "r_div_lo": uid(),
        "r_led": uid(),
        "led": uid(),
        "sw": uid(),
        "tvs1": uid(),
        "tvs2": uid(),
        "d_rev": uid(),
        "buck": uid(),
    }

    # Symbol helpers use lib_id and pin list from KiCad standard libs
    sch = f"""(kicad_sch
\t(version 20250114)
\t(generator "sandwellpump_gen")
\t(generator_version "1.0")
\t(uuid "{uid()}")
\t(paper "A3")
\t(title_block
\t\t(title "Sand Well Pump — Surface Soft-PWM Driver")
\t\t(date "2026-12-11")
\t\t(rev "A")
\t\t(company "sandwellpump")
\t\t(comment 1 "12V H-bridge soft-PWM driver for 2-wire PM linear well pump")
\t\t(comment 2 "MCU: Raspberry Pi Pico (TinyGo). Bridge: TI DRV8871 (3.6A).")
\t\t(comment 3 "Power Pico from USB for bring-up, or 12V→5V buck into VSYS.")
\t\t(comment 4 "ILIM=2R0 → ~3.3A chop. Upgrade path: higher-current PH/EN bridge.")
\t)
\t(lib_symbols)
"""

    # --- Text notes ---
    notes = [
        (20, 20, "SURFACE DRIVER — soft PWM envelope @ ~6 Hz, carrier ~16 kHz"),
        (20, 25, "Pump coil: 2-wire series counter-wound coils. Polarity: +duty=UP, -duty=DOWN."),
        (20, 30, "Pico GP0=IN1, GP1=IN2, GP26=ADC Isense (ILIM), GP15=LED, GP14=RUN switch"),
        (20, 200, "ASSEMBLY: keep motor 12V return short/star to DRV8871 GND. Logic GND common."),
        (20, 205, "BENCH: start FREQ=4Hz, raise I/duty until 30ft lift, then soft-decel until valves quiet."),
    ]
    for x, y, text in notes:
        sch += f"""\t(text "{text}"
\t\t(exclude_from_sim no)
\t\t(at {x} {y} 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uid()}")
\t)
"""

    # Labels / global power
    def gnd(x, y):
        return f"""\t(symbol
\t\t(lib_id "power:GND")
\t\t(at {x} {y} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{uid()}")
{prop("Reference", "#PWR", x, y - 5, True)}
{prop("Value", "GND", x, y + 2.5)}
{prop("Footprint", "", x, y, True)}
{prop("Datasheet", "", x, y, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    def pwr(lib, name, x, y, rot=0):
        return f"""\t(symbol
\t\t(lib_id "power:{lib}")
\t\t(at {x} {y} {rot})
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{uid()}")
{prop("Reference", "#PWR", x, y + 5, True)}
{prop("Value", name, x, y - 3)}
{prop("Footprint", "", x, y, True)}
{prop("Datasheet", "", x, y, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Power flags
    sch += pwr("+12V", "+12V", 60, 45)
    sch += pwr("+5V", "+5V", 95, 45)
    sch += pwr("VSYS", "VSYS", 130, 45)
    sch += pwr("+3V3", "+3V3", 165, 45)
    sch += gnd(60, 120)
    sch += gnd(140, 120)
    sch += gnd(220, 120)

    # J1 power input
    sch += f"""\t(symbol
\t\t(lib_id "Connector:Screw_Terminal_01x02")
\t\t(at 45 70 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['jpwr']}")
{prop("Reference", "J1", 45, 62)}
{prop("Value", "12V_IN", 45, 78)}
{prop("Footprint", "TerminalBlock:TerminalBlock_born_Zb508_1x02_P5.08mm_Horizontal", 45, 70, True)}
{prop("Datasheet", "~", 45, 70, True)}
{prop("Description", "12V battery / supply input", 45, 70, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Fuse
    sch += f"""\t(symbol
\t\t(lib_id "Device:Fuse_Small")
\t\t(at 70 65 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['fuse']}")
{prop("Reference", "F1", 70, 58)}
{prop("Value", "5A", 70, 72)}
{prop("Footprint", "Fuse:Fuseholder_Littelfuse_356_PCB_Clip_5x20mm", 70, 65, True)}
{prop("Datasheet", "~", 70, 65, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Reverse protection diode note - Schottky in series optional; use TVS across supply
    sch += f"""\t(symbol
\t\t(lib_id "Device:D_TVS")
\t\t(at 95 75 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['d_rev']}")
{prop("Reference", "D1", 95, 68)}
{prop("Value", "SMBJ15A", 95, 82)}
{prop("Footprint", "Diode_SMD:D_SMB", 95, 75, True)}
{prop("Datasheet", "~", 95, 75, True)}
{prop("Description", "15V TVS across 12V rail", 95, 75, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Bulk + ceramic on VM
    sch += f"""\t(symbol
\t\t(lib_id "Device:CP")
\t\t(at 120 65 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['c_bulk']}")
{prop("Reference", "C1", 120, 58)}
{prop("Value", "100uF/25V", 120, 72)}
{prop("Footprint", "Capacitor_SMD:CP_Elec_6.3x5.4", 120, 65, True)}
{prop("Datasheet", "~", 120, 65, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
\t(symbol
\t\t(lib_id "Device:C")
\t\t(at 135 65 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['c_cer']}")
{prop("Reference", "C2", 135, 58)}
{prop("Value", "100nF", 135, 72)}
{prop("Footprint", "Capacitor_SMD:C_0805_2012Metric", 135, 65, True)}
{prop("Datasheet", "~", 135, 65, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Buck module as 3-pin connector placeholder (VIN, GND, 5V)
    sch += f"""\t(symbol
\t\t(lib_id "Connector:Conn_01x03_Pin")
\t\t(at 95 100 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['buck']}")
{prop("Reference", "U3", 95, 90)}
{prop("Value", "BUCK_12V_TO_5V", 95, 110)}
{prop("Footprint", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 95, 100, True)}
{prop("Datasheet", "~", 95, 100, True)}
{prop("Description", "COTS mini buck module: 12V in → 5V to Pico VSYS", 95, 100, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "3"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # DRV8871
    sch += f"""\t(symbol
\t\t(lib_id "Driver_Motor:DRV8871DDA")
\t\t(at 190 70 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['drv']}")
{prop("Reference", "U2", 190, 58)}
{prop("Value", "DRV8871DDA", 190, 82)}
{prop("Footprint", "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias", 190, 70, True)}
{prop("Datasheet", "http://www.ti.com/lit/ds/symlink/drv8871.pdf", 190, 70, True)}
{prop("Description", "45V 3.6A brushed H-bridge with current regulation", 190, 70, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "3"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "4"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "5"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "6"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "7"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "8"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "9"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # R_ILIM 2.0 ohm
    sch += f"""\t(symbol
\t\t(lib_id "Device:R")
\t\t(at 215 90 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['r_ilim']}")
{prop("Reference", "R1", 218, 88)}
{prop("Value", "2R0/1W", 218, 93)}
{prop("Footprint", "Resistor_SMD:R_2512_6332Metric", 215, 90, True)}
{prop("Datasheet", "~", 215, 90, True)}
{prop("Description", "ILIM: Ichop≈6.6/R → ~3.3A", 215, 90, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # ADC divider from ILIM
    sch += f"""\t(symbol
\t\t(lib_id "Device:R")
\t\t(at 235 80 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['r_div_hi']}")
{prop("Reference", "R2", 238, 78)}
{prop("Value", "10k", 238, 83)}
{prop("Footprint", "Resistor_SMD:R_0805_2012Metric", 235, 80, True)}
{prop("Datasheet", "~", 235, 80, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
\t(symbol
\t\t(lib_id "Device:R")
\t\t(at 235 95 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['r_div_lo']}")
{prop("Reference", "R3", 238, 93)}
{prop("Value", "10k", 238, 98)}
{prop("Footprint", "Resistor_SMD:R_0805_2012Metric", 235, 95, True)}
{prop("Datasheet", "~", 235, 95, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Pump connector
    sch += f"""\t(symbol
\t\t(lib_id "Connector:Screw_Terminal_01x02")
\t\t(at 250 65 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['jpump']}")
{prop("Reference", "J2", 250, 57)}
{prop("Value", "PUMP_COIL", 250, 73)}
{prop("Footprint", "TerminalBlock:TerminalBlock_born_Zb508_1x02_P5.08mm_Horizontal", 250, 65, True)}
{prop("Datasheet", "~", 250, 65, True)}
{prop("Description", "2-wire downhole coil pair", 250, 65, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Output TVS
    sch += f"""\t(symbol
\t\t(lib_id "Device:D_TVS")
\t\t(at 230 50 90)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['tvs1']}")
{prop("Reference", "D2", 222, 50)}
{prop("Value", "SMBJ24A", 238, 50)}
{prop("Footprint", "Diode_SMD:D_SMB", 230, 50, True)}
{prop("Datasheet", "~", 230, 50, True)}
{prop("Description", "OUT1 to GND TVS", 230, 50, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
\t(symbol
\t\t(lib_id "Device:D_TVS")
\t\t(at 245 50 90)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['tvs2']}")
{prop("Reference", "D3", 237, 50)}
{prop("Value", "SMBJ24A", 253, 50)}
{prop("Footprint", "Diode_SMD:D_SMB", 245, 50, True)}
{prop("Datasheet", "~", 245, 50, True)}
{prop("Description", "OUT2 to GND TVS", 245, 50, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Raspberry Pi Pico — large module
    sch += f"""\t(symbol
\t\t(lib_id "MCU_Module:RaspberryPi_Pico")
\t\t(at 95 160 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['pico']}")
{prop("Reference", "A1", 78, 125)}
{prop("Value", "RaspberryPi_Pico", 100, 125)}
{prop("Footprint", "Module:Raspberry_Pi_Pico_SMD_HandSoldering", 95, 160, True)}
{prop("Datasheet", "https://datasheets.raspberrypi.com/pico/pico-datasheet.pdf", 95, 160, True)}
{prop("Description", "RP2040 Pico module — TinyGo soft-PWM controller", 95, 160, True)}
"""
    # Pico has many pins — include pin uuid stubs for unit 1 (KiCad needs them)
    # Pin numbers on RaspberryPi_Pico symbol are 1-40 style
    for n in range(1, 41):
        sch += f"""\t\t(pin "{n}"
\t\t\t(uuid "{uid()}")
\t\t)
"""
    sch += "\t)\n"

    # RUN switch
    sch += f"""\t(symbol
\t\t(lib_id "Switch:SW_SPST")
\t\t(at 160 145 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['sw']}")
{prop("Reference", "SW1", 160, 138)}
{prop("Value", "RUN", 160, 152)}
{prop("Footprint", "Button_Switch_THT:SW_PUSH_6mm", 160, 145, True)}
{prop("Datasheet", "~", 160, 145, True)}
{prop("Description", "Enable pumping when closed to GND (active low)", 160, 145, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Status LED
    sch += f"""\t(symbol
\t\t(lib_id "Device:LED")
\t\t(at 175 145 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['led']}")
{prop("Reference", "D4", 175, 138)}
{prop("Value", "STATUS", 175, 152)}
{prop("Footprint", "LED_SMD:LED_0805_2012Metric", 175, 145, True)}
{prop("Datasheet", "~", 175, 145, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
\t(symbol
\t\t(lib_id "Device:R")
\t\t(at 190 145 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{parts['r_led']}")
{prop("Reference", "R4", 193, 143)}
{prop("Value", "330R", 193, 148)}
{prop("Footprint", "Resistor_SMD:R_0805_2012Metric", 190, 145, True)}
{prop("Datasheet", "~", 190, 145, True)}
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t\t(pin "2"
\t\t\t(uuid "{uid()}")
\t\t)
\t)
"""

    # Net labels (documentation / ERC guidance — wires to be completed in KiCad)
    labels = [
        (55, 65, "+12V"),
        (80, 65, "+12V"),
        (110, 65, "+12V"),
        (190, 55, "+12V"),
        (100, 95, "+12V"),
        (100, 100, "GND"),
        (100, 105, "+5V"),
        (130, 55, "VSYS"),
        (165, 55, "+3V3"),
        (175, 65, "IN1"),
        (175, 68, "IN2"),
        (215, 80, "ILIM"),
        (235, 87, "ISENSE"),
        (210, 62, "OUT1"),
        (210, 68, "OUT2"),
        (160, 140, "RUN_N"),
        (175, 140, "LED"),
    ]
    for x, y, name in labels:
        sch += f"""\t(label "{name}"
\t\t(at {x} {y} 0)
\t\t(effects
\t\t\t(font
\t\t\t\t(size 1.27 1.27)
\t\t\t)
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uid()}")
\t)
"""

    sch += f"""\t(sheet_instances
\t\t(path "/"
\t\t\t(page "1")
\t\t)
\t)
\t(embedded_fonts no)
)
"""
    OUT.write_text(sch)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
