// What does POV-Ray's aoi pattern really do on different primitives? Same texture, same F, orthographic camera (constant ray direction).
// Black = ink band, red = body. Measured by aoi_measure.py.
#version 3.8;
global_settings { assumed_gamma 1.0 }
camera { orthographic location <0, 0, -10> look_at <0, 0, 0> right 10*x up 3*y }
background { rgb <1, 1, 1> }
#ifndef (F) #declare F = 0.3; #end
#declare Th = 1 - asin(1 - F)/pi;
#declare TI = texture { pigment { rgb 0 } finish { ambient 1 diffuse 0 } }
#declare TB = texture { pigment { rgb <1, 0, 0> } finish { ambient 1 diffuse 0 } }
#declare T = texture { aoi texture_map { [0 TI] [Th TI] [Th TB] [1 TB] } }
// all radius 1 (cone: 1 at the bottom to 0.5 at the top; sweep radius 1), axes along y, centred at x = -4, -2, 0, 2, 4
sphere { <-4, 0, 0>, 1 texture { T } }
cylinder { <-2, -1.4, 0>, <-2, 1.4, 0>, 1 texture { T } }
cone { <0, -1.4, 0>, 1, <0, 1.4, 0>, 0.5 texture { T } }
sphere_sweep { linear_spline 2, <2, -1.2, 0>, 1, <2, 1.2, 0>, 1 texture { T } }
sphere_sweep { cubic_spline 4, <4, -1.6, 0>, 1, <4, -0.5, 0>, 1, <4, 0.5, 0>, 1, <4, 1.6, 0>, 1 texture { T } }
