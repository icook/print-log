// Straight snap-in clip for one round cable. millimetres.
// PROBE of OpenSCAD vs build123d. NOT DIMENSIONALLY VALIDATED; nobody printed it.
bore_r   = 3.2;   // cable bore radius
wall     = 1.2;   // ring wall
opening  = 4.6;   // mouth width
base_t   = 1.2;   // flat back thickness
lip_r    = 0.4;   // rounding on the four mouth corners
length   = 12;    // extrusion along z
$fn      = 128;   // override with -D '$fn=..'

outer_r = bore_r + wall;
cy      = outer_r;         // ring centre height
base_w  = 2 * outer_r;

// C ring only: its only corners are the four mouth corners, so rounding
// it in isolation cannot touch the back plate.
module ring2d() {
    difference() {
        translate([0, cy]) circle(r = outer_r);
        translate([0, cy]) circle(r = bore_r);
        translate([-opening/2, cy]) square([opening, outer_r + 1]);
    }
}
// shrink with sharp (delta) offset, grow with round offset: rounds convex corners
module ring_rounded2d() { offset(r = lip_r) offset(delta = -lip_r) ring2d(); }

module profile2d() {
    ring_rounded2d();
    translate([-base_w/2, 0]) square([base_w, base_t]);
}

linear_extrude(height = length) profile2d();
