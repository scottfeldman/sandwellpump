// SolidCraft remodel of the sand well pump. Units mm. Z=0 at the strainer nose.
// Sketch plane: (x, y) = world (X, Z), revolve about Z.

const PLANE = { origin: [0, 0, 0], x_dir: [1, 0, 0], y_dir: [0, 0, 1] };

const pump_od = 34.93;
const shell_id = 31.62;
const liner_od = 22.0;
const liner_id = 20.0;
const coil_id = 23.6;
const coil_od = 31.0;
const coil_len = 50.0;
const piston_od = 19.6;
const magnet_can_id = 15.4;
const magnet_od = 15.0;
const magnet_id = 10.0;
const magnet_h = 5.0;
const magnet_n = 5;
const pole_h = 10.0;
const flow_od = 9.8;
const flow_id = 7.8;
const z_act0 = 70.0;
const z_act1 = 234.0;
const z_lin0 = 86.0;
const z_lin1 = 216.0;
const pitch = 2.5;
const th_clear = 0.2;
const cable_w = 6.0;
const cable_d = 2.6;

const r_od = pump_od / 2;
const r_shell = shell_id / 2;
const r_lin_o = liner_od / 2;
const r_lin_i = liner_id / 2;
const H = (Math.sqrt(3) / 2) * pitch;
const r_m28_maj = 14.0;
const r_m28_min = (28.0 - 2 * (5 / 8) * H) / 2;
const r_m30_maj = 15.0;
const r_m30_min = (30.0 - 2 * (5 / 8) * H) / 2;
const r_th_ext_root = (28.0 - 0.55 * th_clear) / 2 - (5 * H) / 8;
const r_oring = 13.0;
const r_gland = 11.3;
const r_spigot = 12.5;

function revolve(name: string, pts: number[][]) {
  const sk = name + "_Sk";
  sketch.create({ name: sk, plane: PLANE });
  sketch.line({ points: pts, closed: true });
  sketch.finish({});
  solid.revolve({
    sketch: sk,
    axis: "Z",
    name: name,
    body_name: name,
    operation: "new",
  });
}

function tube(name: string, rOut: number, rIn: number, z0: number, h: number) {
  revolve(name, [
    [rIn, z0],
    [rOut, z0],
    [rOut, z0 + h],
    [rIn, z0 + h],
  ]);
}

function groove(rSpigot: number, rGroove: number, z0: number, z1: number) {
  const depth = rSpigot - rGroove;
  const zLand = z0 + 0.6;
  let zCh = z1 - depth;
  if (zCh < zLand + 1.6) zCh = zLand + 1.6;
  return {
    pts: [
      [rSpigot, z0],
      [rSpigot, zLand],
      [rGroove, zLand],
      [rGroove, zCh],
      [rSpigot, z1],
    ],
    zc: 0.5 * (zLand + zCh),
  };
}

function part(name: string) {
  component.create({ name: name, parent: "root", grounded: name === "02_Actuator_Cartridge" });
}

// Driving dimensions, matching the FreeCAD parameter block.
parameters.add({ name: "pump_od", expression: "34.93 mm", comment: "COTS flux shell OD" });
parameters.add({ name: "casing_id", expression: "40.89 mm", comment: "1-1/2 in Sch 40 ID" });
parameters.add({ name: "liner_id", expression: "20 mm" });
parameters.add({ name: "stroke", expression: "38 mm" });
parameters.add({ name: "th_clear", expression: "0.20 mm", comment: "diametral PETG print clearance" });

// ---------------------------------------------------------------------------
// 02 Actuator
// ---------------------------------------------------------------------------
part("02_Actuator_Cartridge");

tube("Outer_Steel_Flux_Shell", r_od, r_shell, z_act0, z_act1 - z_act0);
solid.box({
  name: "ShellCableNotch",
  corner: [r_od - 3.0, -cable_w / 2, z_act1 - 6.5],
  length: 4.0,
  width: cable_w,
  height: 7.0,
  operation: "cut",
  targets: ["Outer_Steel_Flux_Shell"],
});

tube("SS316_Cylinder_Liner", r_lin_o, r_lin_i, z_lin0, z_lin1 - z_lin0);

const z_div_c = z_act0 + 89.5;
const z_div0 = z_div_c - 2.0;
const z_div1 = z_div_c + 2.0;
const z_coilB0 = z_div0 - coil_len;
const z_coilA1 = z_div1 + coil_len;
tube("Coil_A_Upper_Plus", coil_od / 2, coil_id / 2, z_div1, coil_len);
tube("Coil_B_Lower_Minus", coil_od / 2, coil_id / 2, z_coilB0, coil_len);

const r_coil = coil_id / 2;
const r_bob = r_shell - 0.08;
const coil_ceil = r_bob - r_coil;
const r_seat = r_lin_o + 0.08;
const ledge_h = r_oring - r_seat;
revolve("Coil_Bobbin_Threaded_Core", [
  [r_m28_min, z_act0],
  [r_bob, z_act0],
  [r_bob, z_coilB0],
  [r_coil, z_coilB0],
  [r_coil, z_div0 - coil_ceil],
  [r_bob, z_div0],
  [r_bob, z_div1],
  [r_coil, z_div1],
  [r_coil, z_coilA1 - coil_ceil],
  [r_bob, z_coilA1],
  [r_bob, z_act1],
  [r_m28_min, z_act1],
  [r_m28_min, z_act1 - 11.5],
  [r_oring, z_act1 - 11.5],
  [r_oring, z_lin1],
  [r_seat, z_lin1],
  [r_seat, z_lin0],
  [r_oring, z_lin0 - ledge_h],
  [r_oring, z_act0 + 10.0],
  [r_m28_min, z_act0 + 10.0],
]);
solid.box({
  name: "BobbinWireBoss",
  corner: [r_od - 2.6, -2.7, z_act1 - 6.0],
  length: 2.5,
  width: 5.4,
  height: 7.0,
  operation: "join",
  targets: ["Coil_Bobbin_Threaded_Core"],
});

tube("Bumper_Lower_Viton", r_lin_i - 0.05, 7.0, z_lin0 + 0.5, 3.0);
tube("Bumper_Upper_Viton", r_lin_i - 0.05, 7.0, z_lin1 - 3.5, 3.0);

const c_x = r_od + 0.9;
const c_z = z_act1 - 6.0;
const c_len = 55.0;
solid.box({
  name: "CableWeb",
  corner: [c_x - 1.1, -1.3, c_z],
  length: 2.2,
  width: 2.6,
  height: c_len,
  operation: "new",
  body_name: "Submersible_Cable_14_2",
});
solid.cylinder({
  name: "CableLeft",
  radius: 1.1,
  height: c_len,
  base: [c_x, -1.3, c_z],
  axis: "Z",
  operation: "join",
  targets: ["Submersible_Cable_14_2"],
});
solid.cylinder({
  name: "CableRight",
  radius: 1.1,
  height: c_len,
  base: [c_x, 1.3, c_z],
  axis: "Z",
  operation: "join",
  targets: ["Submersible_Cable_14_2"],
});

// ---------------------------------------------------------------------------
// 03 Plunger, mid-stroke
// ---------------------------------------------------------------------------
part("03_Plunger_Assembly");

const z_p0 = z_act0 + 39.0;
const z_pole0 = z_div_c - pole_h / 2;
const z_mag_bot0 = z_pole0 - magnet_n * magnet_h;
const z_mag_top0 = z_pole0 + pole_h;
const z_mag_top1 = z_mag_top0 + magnet_n * magnet_h;
const r_pis = piston_od / 2;
const r_can = magnet_can_id / 2;
const r_mag = magnet_od / 2;
const r_tube = flow_od / 2;
const r_tube_id = flow_id / 2;
const r_mag_id = magnet_id / 2;
const socket_d = 5.0;
const lip_t = 1.0;
const r_sock = r_pis - lip_t;
const r_insert = r_sock - 0.1;
const r_tube_sock = r_tube + 0.08;
const z_seat = z_mag_bot0;
const z_rim = z_seat + socket_d;
const z_deck = z_mag_top1 + 0.2;
const z_can_top = z_deck + 2.0;
const ball_r = 3.175;
const ball_lift = 2.5;
const pin_hole_d = 1.84;
const z_ucup0 = z_p0 + 2.0;
const z_ucup1 = z_ucup0 + 5.3;
const z_cv2_ball = z_p0 + 5.5;
const z_cv2_pin = z_cv2_ball + ball_r + ball_lift;
const z_seat_oring = z_p0 + 2.5;

for (let i = 0; i < magnet_n; i++) {
  tube("Magnet_Lower_" + (i + 1), r_mag, r_mag_id, z_mag_bot0 + i * magnet_h, magnet_h);
  tube("Magnet_Upper_" + (i + 1), r_mag, r_mag_id, z_mag_top0 + i * magnet_h, magnet_h);
}
tube("Center_Steel_Pole_Shoe", r_mag, r_mag_id, z_pole0, pole_h);

revolve("Plunger_Lower_Piston_Head", [
  [2.4, z_p0],
  [9.5, z_p0],
  [r_pis, z_p0 + 0.8],
  [r_pis, z_ucup0],
  [7.0, z_ucup0],
  [7.0, z_ucup1],
  [r_pis, z_ucup1],
  [r_pis, z_rim],
  [r_sock, z_rim],
  [r_sock, z_seat],
  [r_can, z_seat],
  [r_tube_sock, z_seat],
  [r_tube_sock, z_seat - socket_d],
  [r_tube_id, z_seat - socket_d],
  [r_tube_id, z_ucup1 + 2.0],
  [4.2, z_ucup1 + 2.0],
  [4.2, z_seat_oring + 1.5],
  [3.4, z_seat_oring + 0.5],
  [3.4, z_seat_oring - 0.5],
  [2.4, z_seat_oring - 0.5],
]);
solid.cylinder({
  name: "CV2_PinHole",
  diameter: pin_hole_d,
  height: 40,
  base: [-20, 0, z_cv2_pin],
  axis: "X",
  operation: "cut",
  targets: ["Plunger_Lower_Piston_Head"],
});

const z_seal0 = z_ucup0 + (5.3 - 4.8) / 2;
const z_seal1 = z_seal0 + 4.8;
revolve("Urethane_UCup_Seal_MUU_14x20x4_8", [
  [7.05, z_seal0 + 0.25],
  [9.95, z_seal0 + 0.25],
  [10.0, z_seal1 - 0.25],
  [9.15, z_seal1 - 0.25],
  [8.95, z_seal0 + 2.0],
  [8.05, z_seal0 + 2.0],
  [7.85, z_seal1 - 0.25],
  [7.05, z_seal1 - 0.25],
]);

solid.torus({
  name: "CV2_Seat_ORing",
  body_name: "CV2_Seat_ORing",
  major: 2.9,
  minor: 0.7,
  center: [0, 0, z_seat_oring],
  operation: "new",
});
solid.sphere({
  name: "CV2_Viton_Ball_6_35mm",
  body_name: "CV2_Viton_Ball_6_35mm",
  diameter: 6.35,
  center: [0, 0, z_cv2_ball],
  operation: "new",
});
solid.cylinder({
  name: "CV2_Stop_Pin",
  body_name: "CV2_Stop_Pin",
  radius: 1.0,
  height: 19.5,
  base: [-9.75, 0, z_cv2_pin],
  axis: "X",
  operation: "new",
});

const z_can0 = z_seat + 0.05;
const z_tube0 = z_seat - socket_d + 0.15;
revolve("Plunger_Magnet_Can", [
  [r_tube_id, z_tube0],
  [r_tube, z_tube0],
  [r_tube, z_deck],
  [r_can, z_deck],
  [r_can, z_can0],
  [r_insert, z_can0],
  [r_insert, z_rim],
  [r_pis, z_rim],
  [r_pis, z_can_top],
  [r_tube_id, z_can_top],
]);

// ---------------------------------------------------------------------------
// 04a Inlet
// ---------------------------------------------------------------------------
part("04a_Inlet_CheckValve_Assembly");

const z_inlet_bot = 48.0;
const z_collar1 = 58.0;
const z_spigot_top = z_act0 + 13.9;
const z_gr0 = z_act0 + 10.0;
const z_gr1 = z_act0 + 13.0;
const z_cv1_seat = z_inlet_bot + 5.5;
const z_cv1_ball = z_cv1_seat + 3.0;
const z_cv1_pin = z_cv1_ball + ball_r + ball_lift;
const z_bore0 = z_cv1_pin + 2.0;
const inletGroove = groove(r_spigot, r_gland, z_gr0, z_gr1);
const inletPts: number[][] = [
  [2.4, z_inlet_bot],
  [r_m30_maj, z_inlet_bot],
  [r_m30_maj, z_collar1],
  [r_od, z_collar1],
  [r_od, z_act0],
  [r_m28_maj, z_act0],
  [r_m28_maj, z_gr0],
];
for (const p of inletGroove.pts) inletPts.push(p);
inletPts.push(
  [r_spigot, z_spigot_top - 0.8],
  [r_spigot - 0.8, z_spigot_top],
  [10.0, z_spigot_top],
  [10.0, z_bore0],
  [4.2, z_bore0 - (10.0 - 4.2)],
  [4.2, z_cv1_seat + 1.0],
  [3.4, z_cv1_seat + 0.5],
  [3.4, z_cv1_seat - 0.5],
  [2.4, z_cv1_seat - 0.5],
);
revolve("Inlet_CheckValve_Housing", inletPts);

const flatZ0 = z_collar1 + 1.0;
const flatH = Math.max(z_act0 - z_collar1 - 2.0, 8.0);
solid.box({
  name: "InletFlatPos",
  corner: [-30, 15.5, flatZ0],
  length: 60,
  width: 30,
  height: flatH,
  operation: "cut",
  targets: ["Inlet_CheckValve_Housing"],
});
solid.box({
  name: "InletFlatNeg",
  corner: [-30, -45.5, flatZ0],
  length: 60,
  width: 30,
  height: flatH,
  operation: "cut",
  targets: ["Inlet_CheckValve_Housing"],
});
solid.cylinder({
  name: "CV1_PinHole",
  diameter: pin_hole_d,
  height: 50,
  base: [-25, 0, z_cv1_pin],
  axis: "X",
  operation: "cut",
  targets: ["Inlet_CheckValve_Housing"],
});

const glandTube = 0.75;
solid.torus({
  name: "Inlet_Housing_ORing",
  body_name: "Inlet_Housing_ORing",
  major: 12.15,
  minor: glandTube,
  center: [0, 0, inletGroove.zc],
  operation: "new",
});
solid.torus({
  name: "CV1_Seat_ORing",
  body_name: "CV1_Seat_ORing",
  major: 2.9,
  minor: 0.7,
  center: [0, 0, z_cv1_seat],
  operation: "new",
});
solid.sphere({
  name: "CV1_Viton_Ball_6_35mm",
  body_name: "CV1_Viton_Ball_6_35mm",
  diameter: 6.35,
  center: [0, 0, z_cv1_ball],
  operation: "new",
});
solid.cylinder({
  name: "CV1_Stop_Pin",
  body_name: "CV1_Stop_Pin",
  radius: 1.0,
  height: 34.9,
  base: [-17.45, 0, z_cv1_pin],
  axis: "X",
  operation: "new",
});

// ---------------------------------------------------------------------------
// 04b Strainer
// ---------------------------------------------------------------------------
part("04b_Sand_Strainer_Assembly");

revolve("Sand_Strainer_Basket", [
  [r_m30_min, z_inlet_bot],
  [r_od, z_inlet_bot],
  [r_od, z_collar1],
  [r_m30_min, z_collar1],
]);
revolve("StrainerNose", [
  [0.01, 0.0],
  [6.0, 2.0],
  [13.0, 7.0],
  [16.8, 12.5],
  [16.8, 15.0],
  [13.8, 15.0],
  [10.0, 9.5],
  [0.01, 5.5],
]);
tube("StrainerShell", 16.8, 13.8, 14.0, z_inlet_bot - 14.0);
solid.combine({
  name: "JoinStrainerShell",
  target: "Sand_Strainer_Basket",
  tools: ["StrainerShell"],
  operation: "join",
});
solid.combine({
  name: "JoinStrainerNose",
  target: "Sand_Strainer_Basket",
  tools: ["StrainerNose"],
  operation: "join",
});

const slotH = Math.min(18.0, z_inlet_bot - 14.0 - 6.0);
const slotZ0 = 16.0;
sketch.create({
  name: "StrainerSlot_Sk",
  plane: { origin: [0, 0, 0], x_dir: [0, 1, 0], y_dir: [0, 0, 1] },
});
sketch.slot.overall({ p0: [0, slotZ0], p1: [0, slotZ0 + slotH], width: 7.0 });
sketch.finish({});
solid.extrude({
  name: "StrainerSlot",
  sketch: "StrainerSlot_Sk",
  distance: 44,
  direction: "symmetric",
  operation: "cut",
  targets: ["Sand_Strainer_Basket"],
});
solid.pattern.circular({
  name: "StrainerSlots",
  features: ["StrainerSlot"],
  axis: "Z",
  count: 6,
});

tube("Sand_Screen_100Mesh_SS", 17.1, 16.6, 14.5, z_inlet_bot - 15.0);

// ---------------------------------------------------------------------------
// 01 Top cap
// ---------------------------------------------------------------------------
part("01_Top_Cap_Assembly");

const z_cap0 = z_lin1 + 1.0;
const z_cap_od0 = z_act1 + (r_od - r_th_ext_root);
const z_cap_collar = z_cap_od0 + 7.0;
const z_cap_cone1 = z_cap_collar + (r_od - 8.0);
const z_barb0 = z_cap_cone1 + (8.0 - 5.3);
const z_crest1 = z_barb0 + 1.4;
const z_valley1 = z_crest1 + 2.5;
const z_crest2 = z_valley1 + 2.0;
const z_cap_tip = z_crest2 + 3.5;
const capGroove = groove(r_spigot, r_gland, z_cap0 + 1.0, z_cap0 + 4.9);
const capPts: number[][] = [
  [5.1, z_cap0],
  [r_spigot - 0.8, z_cap0],
  [r_spigot, z_cap0 + 0.8],
];
for (const p of capGroove.pts) capPts.push(p);
capPts.push(
  [r_spigot, z_cap0 + 5.9],
  [r_m28_maj, z_cap0 + 5.9],
  [r_m28_maj, z_act1],
  [r_od, z_cap_od0],
  [r_od, z_cap_collar],
  [8.0, z_cap_cone1],
  [5.3, z_barb0],
  [6.05, z_crest1],
  [6.05, z_crest1 + 1.0],
  [5.3, z_valley1],
  [6.05, z_crest2],
  [6.05, z_crest2 + 1.0],
  [5.45, z_cap_tip],
  [4.6, z_cap_tip],
  [4.6, z_act1 + 2.0],
  [5.1, z_cap0 + 11.0],
);
revolve("Top_Cap_Integral_PEX_Barb", capPts);

const capFlatH = z_cap_collar - z_act1 + 4.0;
solid.box({
  name: "CapFlatPos",
  corner: [-30, 15.5, z_act1],
  length: 60,
  width: 30,
  height: capFlatH,
  operation: "cut",
  targets: ["Top_Cap_Integral_PEX_Barb"],
});
solid.box({
  name: "CapFlatNeg",
  corner: [-30, -45.5, z_act1],
  length: 60,
  width: 30,
  height: capFlatH,
  operation: "cut",
  targets: ["Top_Cap_Integral_PEX_Barb"],
});
solid.box({
  name: "CapCableNotch",
  corner: [r_od - cable_d, -cable_w / 2, z_act1 - 0.5],
  length: cable_d + 2.0,
  width: cable_w,
  height: z_cap_collar - z_act1 + 6.0,
  operation: "cut",
  targets: ["Top_Cap_Integral_PEX_Barb"],
});
const eye_r = 2.5;
const eye_x = -(r_od - eye_r - 3.0);
const eye_z = z_cap_od0 + 3.5;
const chord = Math.sqrt(Math.max(r_od * r_od - eye_x * eye_x, 1.0));
const hole_len = 2 * chord + 6.0;
solid.cylinder({
  name: "LanyardEye",
  diameter: 5.0,
  height: hole_len,
  base: [eye_x, -hole_len / 2, eye_z],
  axis: "Y",
  operation: "cut",
  targets: ["Top_Cap_Integral_PEX_Barb"],
});
solid.torus({
  name: "Top_Cap_ORing",
  body_name: "Top_Cap_ORing",
  major: 12.15,
  minor: glandTube,
  center: [0, 0, capGroove.zc],
  operation: "new",
});

component.activate({ component: "root" });

const bodies = inspect.measure({ names_only: true });
console.log("bodies " + bodies.body_count);
console.log("tip " + z_cap_tip + " inlet_oring " + inletGroove.zc + " cap_oring " + capGroove.zc);
bodies;
