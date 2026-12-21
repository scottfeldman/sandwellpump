# Sand well pump bill of materials

From the SolidCraft model `cad/sand_well_pump.sc` (30 bodies). Supplier prices were checked on 20 Dec 2026 and exclude shipping and tax.

Priced stock for one pump is about $130 before cable length, magnet wire, and stock for the make parts. Only the flux shell has a material assigned in the model. Every other body is still Default, so model mass is a placeholder weight.

Four lines need a size check before ordering: the liner, inlet O-ring, discharge barb, and cable stub. The check valves are printed PETG balls on hard cone seats, with no seat O-rings and no stop pins.

## Parts

| Part | Qty | Model | How | Source | Price | Note |
|------|-----|-------|-----|--------|-------|------|
| Flux shell | 1 | 154 mm of 34.925 OD x 31.623 ID tube | Buy and cut | [OnlineMetals 7788](https://www.onlinemetals.com/en/buy/carbon-steel/1-375-od-x-0-065-wall-x-1-245-id-carbon-steel-round-tube-a513-type-5-dom/pid/7788), A513 Type 5 DOM, 1.375 x 0.065 in | $14.83 / 12 in | Cut to 154 mm. Carbon steel. Model assigns Steel. A corrosion finish is still needed for well service. |
| Cylinder liner | 1 | 130 mm of 22.000 OD x 20.000 ID | Fit check | [OnlineMetals 12956](https://www.onlinemetals.com/en/buy/stainless-steel/0-875-od-x-0-049-wall-x-0-777-id-stainless-round-tube-316-seamless/pid/12956), 316 seamless, 7/8 x 0.049 in | $15.33 / 12 in | Nearest US 316 stock is 22.225 OD x 19.736 ID. Bumper OD is 19.90 mm, so the bumpers will not enter that ID. A 22 x 1 mm 316 tube was not found in US retail stock. |
| Ring magnets | 10 | 15 OD x 10 ID x 5 mm | Buy | [Apex Magnets M15105mmR](https://www.apexmagnets.com/magnets/15-x-10-x-5-mm-rings-neodymium-magnet), N48 nickel, pack of 10 | $17.99 / pack | Size matches the model. Grade is not specified in the model. N48 is the stocked grade at this size. |
| Piston U-cup | 1 | MUU 14 x 20 x 4.8 | Buy | [AMSeal MUU-14X20X4.8](https://www.amseal.com/index_files/products/2802.html) urethane | $3.44 | Catalog size matches the body name. Gland width in the model is 5.3 mm. |
| Inlet housing O-ring | 1 | 22.8 ID x 1.5 CS | Fit check | [The O-Ring Store V1.50X023](https://www.theoringstore.com/store/index.php?main_page=product_info&products_id=2927), Viton 23 ID x 1.5 CS | $0.27 | Closest stock ring. Model ID is 0.2 mm smaller than 23 mm. Gland radius in the model is 11.3 mm. This ring seals the housing joint. It is not a valve seat. |
| Stroke bumpers | 2 | 19.90 OD x 14 ID x 3.0 mm | Buy and cut | [Discount Rubber Direct](https://discountrubberdirect.com/product/commercial-grade-viton-18-12-x-12/), 1/8 in Viton, 12 x 12 in | $55.00 / sheet | Cut both rings from one sheet. Sheet thickness is 3.175 mm; the model is 3.0 mm. McMaster 9473K63 is the same sheet size; that page did not show a price. |
| Sand screen | 1 | 100 mesh, 34.2 OD x 33.2 ID x 33 mm tall | Buy and cut | [McMaster 9319T183](https://www.mcmaster.com/products/mesh/mesh-size~100-100/), 316, 100 x 100 mesh, 1 x 1 ft | $15.14 | Wrap and seam a strip. Developed length is about 106 mm. Model body is a solid sleeve standing in for the mesh. |
| Pole shoe | 1 | 15 OD x 10 ID x 10 mm, named steel | Buy and cut | [OnlineMetals 4794](https://www.onlinemetals.com/en/buy/carbon-steel/0-625-carbon-steel-round-bar-1018-cold-finish/pid/4794), 1018 bar, 5/8 in | $4.57 / 12 in | Machine the ring from bar. Model material is still Default. |
| Discharge adapter | 1 | 1/2-14 NPT, barb OD 11.96 mm | Fit check | [Home Depot SharkBite UC120LFA](https://www.homedepot.com/p/SharkBite-1-2-in-PEX-Barb-x-MIP-Brass-Adapter-Fitting-UC120LFA/202270581), 1/2 PEX barb x 1/2 MIP | $2.23 | NPT major diameter matches 21.34 mm. Modeled barb OD is 11.96 mm. 1/2 in PEX ID is 0.475 in, 12.07 mm, so this barb is smaller than the tube ID. |
| Submersible cable | well length | Named 14/2; modeled stub is 31 mm | Fit check | [Nassau National Cable](https://nassaunationalcable.com/products/14-2-heavy-duty-flat-w-grnd-thw-submersible-pump-cable-copper-pvc-600v), 14/2 flat with ground | $1.35 / ft | Buy length from well depth. Catalog flat cable is 0.261 x 0.592 in. The modeled stub is about 2.2 x 4.8 mm. |
| Coil bobbin | 1 | Printed or machined body, NPT top | Make | Make | — | Material is Default. The build script notes a 0.20 mm PETG print clearance and does not assign a material. |
| Coils A and B | 2 | 23.6 ID x 31.0 OD x 50 mm | Make | Wind | — | Wire gauge, turns, and resistance are not in the model. |
| Piston head | 1 | 19.6 OD, U-cup groove, 6.5 mm cone seat | Make | Make | — | CV2 seat. Material is Default. |
| CV2 ball | 1 | 9.19 mm PETG | Make | Make | — | Drop it into the piston before the magnet can goes on. The can spider stops the lift at 1.77 mm. |
| Magnet can | 1 | Can and flow tube, three-arm spider at the tube mouth | Make | Make | — | Spider arms are 1.6 mm wide and 2.0 mm thick. Material is Default. |
| Inlet housing | 1 | Housing with wrench flats, 11.0 mm cone seat | Make | Make | — | CV1 seat. Material is Default. |
| CV1 ball | 1 | 16 mm PETG | Make | Make | — | Drops in through the 20 mm top bore. |
| CV1 spider | 1 | Three-arm stop, feet on the 22 mm ledge | Make | Make | — | Printed stop. The feet snap past the 20 mm bore and rest on the ledge. |
| Strainer basket | 1 | Slotted basket, nose at Z 0 | Make | Make | — | Material is Default. |

## Outside this model

The well casing is a parameter only: 1-1/2 in Schedule 40, ID 40.89 mm. It is not a body. The surface driver lives in the KiCad project and is not part of this mechanical BOM. Magnet wire stays unsourced until the coil gauge is chosen.
