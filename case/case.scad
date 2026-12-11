// The printed case for the DinoLight board. Made by make_case.py, which writes build/data.scad (the board's
// facts and the sizes) and build/top.stl (everything under the sculpted outer surface) and then runs this.
// z = 0 is the parts side of the board; the board is z = -1.6 to 0; the case is above it and its rim comes
// down beside the board's edge.
//
//   mode = "case"     the case
//   mode = "body" / "eye" / "leds"   the finished case (dino_case.stl) cut into three pieces for three colours
//   mode = "check"    whatever of the case lies inside the board, a part or the cell (should be nothing)
//   mode = "fit"      the case with the board, parts and cell in it, for pictures
//   mode = "half"     the case cut along the body, for pictures
//   mode = "plan"     the hollow seen from above (2D), for the plan picture
include <build/data.scad>
mode = "case";
$fn = 48;
BIG = 40;
e = 0.01;

module board2d() polygon(outline);
module slot2d() offset(r = slot) board2d();
// the case's side of the line where it ends, across the upper lobe of the tail fin; back = further in
module past_cut(back = 0, depth = 600) translate(cut_c) rotate(cut_a) translate([back, -300]) square([depth, 600]);
module out2d() intersection() { offset(r = rim) board2d(); past_cut(); }
module top(down = 0) translate([0, 0, -down]) import("build/top.stl", convexity = 6);
module rect(b) translate([b[0], b[1]]) square([b[2] - b[0], b[3] - b[1]]);
module ring(c, r0, r1) translate(c) difference() { circle(r1); circle(r0); }

shroud_r = [3.5, 4.5];   // a tube round the eye LED, so its light stays in the eye
shroud_z = 1.9;          // how far above the board the eye's tube stops
block_z = 0.5;           // and the blocks that hold the cell (no parts under them)
lintel_z = 3.9;          // solid above this, behind the belly wall, over the USB socket and the switch
pupil = [0.9, 3.8];       // the slit, as a separately coloured piece (the sculpting and the thick wall are make_case.py's)
guide_r = 2.2;
guide_z = 2.2;         // the buttons are 1.6 mm tall

// places over the board that stay solid: the two flippers (no parts there) and the wall across the tail
module solid2d() {
    for (f = flippers) polygon(f);
    past_cut(-1, 1 + end_wall);
}
module hang2d() {        // things that hang from the roof into the hollow
    ring(eye, shroud_r[0], shroud_r[1]);
}
module blocks2d() for (r = blocks) rect(r);
// A buttress on each of the cell's holders, on the side away from the cell: upright up to z0, then leaning
// out at holder_slope from upright until it meets the roof. h = [x0, y0, x1, y1, dx, dy, z0]
module buttresses() for (h = holders) {
    lean = BIG * tan(holder_slope);
    hull() {
        translate([0, 0, h[6]]) linear_extrude(e) rect(h);
        translate([0, 0, h[6] + BIG]) linear_extrude(e) hull() { rect(h); translate([h[4] * lean, h[5] * lean]) rect(h); }
    }
}
// Each boss widens at 45 degrees into the roof, starting boss_flare below the lowest ceiling near it
module flares() for (i = [0 : len(bosses) - 1]) translate([bosses[i][0], bosses[i][1], boss_zf[i]]) {
    cylinder(h = boss_flare, r1 = boss_rs[i], r2 = boss_rs[i] + boss_flare);
    translate([0, 0, boss_flare - e]) cylinder(h = BIG, r = boss_rs[i] + boss_flare);
}
// where the buttresses and flares may not go: every part with its gap and air, and the cell's pocket
module keepout() {
    for (b = part_solids) translate([b[0] - part_gap, b[1] - part_gap, -1])
        cube([b[2] - b[0] + 2 * part_gap, b[3] - b[1] + 2 * part_gap, b[4] + part_air + 1]);
    translate([pocket[0], pocket[1], -1]) cube([pocket[2] - pocket[0], pocket[3] - pocket[1], cell[4] + 0.3 + 1]);
}
module guides2d() for (c = buttons) translate(c) circle(guide_r);   // a tube down to each button, to steer a pin
module cav_raw2d() difference() {
    intersection() {
        union() {
            // r, not delta: a mitred inset leaves a long spike of solid at each sharp inside corner of the board
            difference() { offset(r = -ledge) board2d(); solid2d(); }
            for (b = part_boxes) rect(b);
        }
        slot2d();
        past_cut(end_wall);
    }
    for (i = [0 : len(bosses) - 1]) translate(bosses[i]) circle(boss_rs[i]);
    hang2d();
    blocks2d();
    guides2d();
}
// the hollow, without any slot narrower than 1.2 mm (such as between a boss and the wall beside it) and
// without any sliver of solid thinner than 0.8 mm (such as between two parts' clearances)
module cav2d() offset(r = -0.4) offset(r = 1.0) offset(r = -0.6) cav_raw2d();

// A way through the belly wall, x0 to x1 and from the rim's bottom up to z1, with rounded top corners.
// The wall keeps its full thickness round it. flare: how much wider and taller it is at the outside face.
module belly_cut(x0, x1, z1, flare = 0) {
    r = 1.2;
    hull() for (o = [0, 1]) translate([0, belly_y + 0.05 - o * (rim + 0.4), 0]) rotate([90, 0, 0])
        linear_extrude(0.02) hull() {
            translate([x0 - o * flare, -5]) square([x1 - x0 + 2 * o * flare, 1]);
            for (x = [x0 - o * flare + r, x1 + o * flare - r]) translate([x, z1 + o * flare - r]) circle(r);
        }
}

// ridges on the inside of the rim, just under the board's bare face: the board clicks past them
module clicks() intersection() {
    union() {
        translate([0, 0, -1.8 - 0.55]) linear_extrude(0.55) difference() { offset(r = slot + 0.1) board2d(); offset(r = -click) board2d(); }
        translate([0, 0, -1.8 - 0.85]) linear_extrude(0.3 + e) difference() { offset(r = slot + 0.1) board2d(); offset(r = -click / 2) board2d(); }
    }
    translate([0, 0, -rim_below]) linear_extrude(BIG) for (c = clicks) translate(c) circle(1.6);
}

module case() { shell(); clicks(); }
module shell() difference() {
    intersection() { translate([0, 0, -rim_below]) linear_extrude(BIG) out2d(); top(); }
    // where the board sits, with a lead-in
    translate([0, 0, -rim_below - 1]) linear_extrude(rim_below + 1) slot2d();
    translate([0, 0, -rim_below - e]) linear_extrude(0.2) offset(r = slot + 0.3) board2d();
    translate([0, 0, -rim_below - e]) linear_extrude(0.4) offset(r = slot + 0.15) board2d();
    // the hollow: its ceiling is the outer surface moved down by the roof thickness
    difference() {
        intersection() { translate([0, 0, -e]) linear_extrude(BIG) cav2d(); top(roof); }
        // not above the USB socket and the switch, behind the belly wall: solid there stiffens the wall
        translate([usb_x - 9, belly_y - slot, lintel_z]) cube([switch_x + 6 - usb_x + 9, 4.8, BIG]);
        // two bars across the roof that come down to just over the cell, so it cannot rattle up and down
        for (x = [cell[0] + 7, cell[2] - 9.5]) translate([x, cell[1] - 3, cell[4] + 0.3]) cube([2.5, cell[3] - cell[1] + 6, BIG]);
        difference() { union() { buttresses(); flares(); } keepout(); }
        // over the eye the ceiling is a surface of its own (below)
        translate([eye[0], eye[1], -1]) cylinder(r = eye_r + 0.5, h = BIG);
    }
    // the solid places stand 0.3 mm off the board, so it seats on the ledge and the two bosses
    // (grown by a hair so that no skin is left where two cuts would otherwise share a face)
    translate([0, 0, -e]) linear_extrude(0.3) intersection() { offset(delta = 0.02) solid2d(); slot2d(); }
    translate([0, 0, -e]) linear_extrude(shroud_z) offset(delta = 0.02) hang2d();
    translate([0, 0, -e]) linear_extrude(guide_z) offset(delta = 0.02) guides2d();
    translate([0, 0, -e]) linear_extrude(block_z) offset(delta = 0.02) blocks2d();
    // a pocket for each spine LED: thin wall beside it, thin roof over it, thin floor beside the board's edge
    for (p = led_pockets) intersection() {
        translate([0, 0, led_floor - rim_below]) linear_extrude(BIG)
            intersection() { polygon(p); offset(r = rim - thin) board2d(); }
        top(thin);
    }
    // the eye: the wall thins smoothly to eye_wall over the LED and stays thick under the slit pupil. Its
    // ceiling is a surface of its own (build/eye.stl, see eye_solid in make_case.py), not the outer surface
    // moved down: that left slivers round the eyeball's edge
    intersection() { translate([eye[0], eye[1], -e]) cylinder(r = eye_r + 0.55, h = BIG); import("build/eye.stl", convexity = 6); }
    for (c = bosses) translate([c[0], c[1], -e]) cylinder(d = insert_d, h = insert_depth);
    for (c = buttons) translate([c[0], c[1], -1]) cylinder(d = button_d, h = BIG);
    translate([nostril[0], nostril[1], -1]) cylinder(d = nostril_d, h = BIG);
    // USB: room for a plug's whole moulding (up to 12.35 x 6.5 mm, centred on the socket), so it seats fully
    belly_cut(usb_x - 6.5, usb_x + 6.5, 5.1);
    // the switch: an open notch with the knob standing in it, wider and taller at the outside for a fingertip
    belly_cut(switch_x - 4.0, switch_x + 4.0, 2.6, 1.2);                     // stops 1.5 mm short of the front flipper
}

module contents(grow = 0) {
    color("green") translate([0, 0, -1.6]) linear_extrude(1.6) offset(delta = grow) board2d();
    color("dimgray") for (b = part_solids) translate([b[0] - grow, b[1] - grow, 0])
        cube([b[2] - b[0] + 2 * grow, b[3] - b[1] + 2 * grow, b[4] + grow]);
    color("white") for (p = led_bodies) linear_extrude(2.0 + grow) offset(delta = grow) polygon(p);
    color("silver") translate([cell[0], cell[1], 0]) cube([cell[2] - cell[0], cell[3] - cell[1], cell[4]]);
}

// the pieces for printing in three colours
module done() import("dino_case.stl", convexity = 10);
module eye_zone() translate([0, 0, -BIG]) linear_extrude(2 * BIG) translate(eye)
    difference() { circle(eye_ball); square(pupil, center = true); }
// one strip along the spine that takes in every LED's pocket and the thin walls round it
module led_zone() translate([0, 0, -BIG]) linear_extrude(2 * BIG) offset(r = -2.2) offset(r = 3.0) for (p = led_pockets) polygon(p);

if (mode == "case") case();
if (mode == "body") difference() { done(); eye_zone(); led_zone(); }
if (mode == "eye") intersection() { done(); eye_zone(); }
if (mode == "leds") intersection() { done(); led_zone(); }
if (mode == "check") intersection() { case(); contents(0.15); }
if (mode == "fit") { case(); contents(); }
if (mode == "half") intersection() { case(); translate([0, -55, -5]) cube([300, 300, 60]); }
if (mode == "plan") cav2d();
