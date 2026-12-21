# Sand Well Pump

## Layout

| Path | Contents |
|------|----------|
| `cad/` | SolidCraft pump model (`build_pump_solidcraft.ts`, `sand_well_pump.sc`, section PDF) |
| `electronics/surface_driver/` | KiCad project for the 12V soft-PWM surface driver |
| `firmware/pump_driver/` | TinyGo firmware for Raspberry Pi Pico |
| `tools/tinygo/` | Local TinyGo toolchain (gitignored) |
| `docs/` | Notes, including the mechanical [BOM](docs/BOM.md) |

## Bill of materials

The pump BOM, with quantities from the SolidCraft model and supplier links, is in [`docs/BOM.md`](docs/BOM.md).

## Surface electronics

Open `electronics/surface_driver/surface_driver.kicad_pro` in KiCad.

- **A1** Raspberry Pi Pico — soft-PWM controller (TinyGo)
- **U2** DRV8871 — 12V H-bridge to the 2-wire downhole coil
- **J1** 12V in · **J2** pump coil out · **SW1** RUN · **D4** status LED
- **R1** `2R0` sets ~3.3A current chop on ILIM

Regenerate schematic symbols placement from the generator if needed:

```bash
python3 electronics/surface_driver/gen_schematic.py
```

Then open in KiCad and wire labeled nets (`+12V`, `IN1`, `IN2`, `OUT1`, `OUT2`, `ILIM`, `ISENSE`, `RUN_N`, `LED`, `VSYS`).

## Firmware

```bash
cd firmware/pump_driver
make build    # → pump_driver.uf2
make flash    # needs Pico in bootsel / already enumerating
```

Pin map: GP0=IN1, GP1=IN2, GP14=RUN (active low), GP15=LED, GP26=ISENSE.
