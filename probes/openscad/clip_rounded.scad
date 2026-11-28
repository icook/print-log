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


// ---- 3D rounding of the end-face perimeter edges (z=0 and z=length), radius edge_r ----
edge_r  = 0.4;
steps   = 6;       // stack: slices per end (quarter-circle quantised into this many steps)
method  = 0;       // 0 = offset stack, 1 = minkowski, 2 = hull-per-slab (expected to fail)

// 0: stack of thin extrusions, each inset by the quarter-circle profile. Staircase, not smooth.
module stack() {
    // middle at full profile
    translate([0, 0, edge_r]) linear_extrude(height = length - 2 * edge_r) profile2d();
    for (i = [0 : steps - 1]) {
        z0 = i * edge_r / steps;            // slab bottom height above the end face
        zm = (i + 0.5) * edge_r / steps;    // sample height
        inset = edge_r - sqrt(edge_r * edge_r - (edge_r - zm) * (edge_r - zm));
        h = edge_r / steps;
        translate([0, 0, z0]) linear_extrude(height = h + 0.001) offset(r = -inset) profile2d();
        translate([0, 0, length - z0 - h - 0.001]) linear_extrude(height = h + 0.001)
            offset(r = -inset) profile2d();
    }
}

// 1: erode the profile, extrude shorter, grow back with a sphere. Also rounds every convex
// corner along z (e.g. the back-plate corners), which the reference part does not have.
module mink() {
    minkowski() {
        translate([0, 0, edge_r]) linear_extrude(height = length - 2 * edge_r)
            offset(delta = -edge_r) profile2d();
        sphere(r = edge_r, $fn = 24);
    }
}

// 2: hull of the (convex-hull) end slabs; a C ring is not convex so this fills the bore.
module hulled() {
    hull() {
        translate([0, 0, edge_r]) linear_extrude(height = length - 2 * edge_r) profile2d();
        translate([0, 0, 0]) linear_extrude(height = length) offset(delta = -edge_r) profile2d();
    }
}

if (method == 0) stack();
else if (method == 1) mink();
else hulled();
