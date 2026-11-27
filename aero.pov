// ============================================================================
//  "Aero" — a 3-second Frutiger Aero clip for POV-Ray 3.7
//  Glossy hills, aqua water, a glass orb with a little globe inside,
//  iridescent soap bubbles and glowing aurora ribbons.
//  clock runs 0 -> 1 over the whole clip.
// ============================================================================
#version 3.7;

#include "colors.inc"
#include "transforms.inc"

#declare T   = clock;
#declare TAU = 2*pi;

global_settings {
  assumed_gamma 1.0
  max_trace_level 20
  adc_bailout 0.002
}

// ---------------------------------------------------------------- camera ----
// slow glide forward with a slight rise and drift to the right
#declare CamPos  = <-0.9 + 0.9*T, 1.15 + 0.30*T, -9.0 + 1.8*T>;
#declare CamLook = < 0.3 + 0.2*T, 2.35, 0>;

camera {
  perspective
  location CamPos
  look_at  CamLook
  right    x*image_width/image_height
  angle    58
}

// ---------------------------------------------------------------- lights ----
#declare SunDir = vnormalize(<-0.48, 0.36, 1>);

light_source { SunDir*5000 color rgb <1.35, 1.28, 1.15> }                // sun
light_source { CamPos + <3, 9, -6> color rgb <0.38, 0.46, 0.55> shadowless } // front fill

// Soft "studio window" that only shows up in reflections: gives the glossy
// gel-like sheen on the orb, bubbles and hills that defines the Aero look.
box {
  <-6, -0.05, -3>, <6, 0.05, 3>
  texture { pigment { rgb 1 } finish { ambient 0 diffuse 0 emission 2.2 } }
  rotate -25*x
  translate <1.5, 16, -14>
  no_image no_shadow
}

// ------------------------------------------------------------------- sky ----
sky_sphere {
  pigment {
    gradient y
    color_map {
      [0.00 rgb <0.86, 0.97, 1.00>]
      [0.07 rgb <0.52, 0.86, 1.00>]
      [0.30 rgb <0.12, 0.55, 0.98>]
      [1.00 rgb <0.02, 0.22, 0.72>]
    }
  }
  // fluffy clouds drifting slowly
  pigment {
    bozo
    turbulence 0.65
    octaves 6 omega 0.55 lambda 2.1
    color_map {
      [0.00 rgbt <1, 1, 1, 1.00>]
      [0.52 rgbt <1, 1, 1, 1.00>]
      [0.68 rgbt <0.97, 0.99, 1, 0.45>]
      [1.00 rgbt <1, 1, 1, 0.02>]
    }
    scale <0.30, 0.07, 0.30>
    translate <0.06*T, 0.02, 0.015*T>
  }
  // sun glow
  pigment {
    spherical
    color_map {
      [0.00 rgbt <1.00, 1.00, 1.00, 1.00>]
      [0.50 rgbt <1.00, 0.99, 0.90, 0.70>]
      [0.88 rgbt <1.00, 1.00, 0.96, 0.05>]
      [1.00 rgbt <1.00, 1.00, 1.00, 0.00>]
    }
    scale 0.40
    translate SunDir
  }
}

// ----------------------------------------------------------------- water ----
plane {
  y, 0
  texture {
    pigment { rgb <0.00, 0.40, 0.55> }
    normal {
      average
      normal_map {
        [1 waves 0.10 frequency 1.0 phase T       scale <0.9, 1, 0.45> turbulence 0.25]
        [1 waves 0.06 frequency 1.0 phase T*2 + .3 scale <0.35, 1, 0.22> rotate 35*y]
      }
    }
    finish {
      ambient 0 diffuse 0.22
      specular 1.4 roughness 0.0015
      reflection { 0.18, 1.0 fresnel }
      conserve_energy
    }
  }
  interior { ior 1.33 }
}

// ----------------------------------------------------------------- hills ----
#macro GrassTex(Lo, Mid, Hi)
  texture {
    pigment {
      gradient y
      color_map {
        [0.00 rgb Lo]
        [0.45 rgb Mid]
        [1.00 rgb Hi]
      }
    }
    finish {
      ambient 0 diffuse 0.80
      specular 0.55 roughness 0.012
      reflection { 0.0, 0.18 fresnel }
    }
  }
#end

#macro Hill(Sc, Pos, Lo, Mid, Hi)
  sphere {
    0, 1
    GrassTex(Lo, Mid, Hi)
    interior { ior 1.4 }
    scale Sc
    translate Pos
  }
#end

// far right ridge (paler: atmospheric distance)
Hill(<30, 8.5, 16>, < 24, -1.0, 58>, <0.18,0.52,0.30>, <0.36,0.74,0.32>, <0.66,0.90,0.45>)
// big left hill
Hill(<30, 10.5, 15>, <-24, -1.6, 42>, <0.04,0.36,0.08>, <0.20,0.64,0.10>, <0.58,0.92,0.20>)
// small island in the middle distance
Hill(<9, 2.6, 5>,   <  9, -0.6, 24>, <0.05,0.40,0.10>, <0.25,0.70,0.12>, <0.62,0.94,0.25>)

// -------------------------------------------------------------- glass orb ---
#declare OrbR   = 1.30;
#declare OrbPos = <2.35, 2.55 + 0.12*sin(TAU*(T*0.5 + 0.15)), 1.6>;

#declare GlassMat = material {
  texture {
    pigment { rgbf <0.94, 1.00, 1.00, 0.97> }
    finish {
      ambient 0 diffuse 0
      specular 1.6 roughness 0.0006
      reflection { 0.04, 1.0 fresnel }
      conserve_energy
    }
  }
  interior {
    ior 1.45
    fade_distance 3.0
    fade_power 1001
    fade_color <0.45, 0.92, 0.95>
  }
}

// small glossy eco-globe that spins inside the orb
#declare Globe = sphere {
  0, 0.58
  texture {
    pigment {
      bozo
      turbulence 0.9 octaves 5 lambda 2.4
      color_map {
        [0.00 rgb <0.00, 0.30, 0.80>]
        [0.50 rgb <0.05, 0.55, 0.95>]
        [0.53 rgb <0.95, 0.95, 0.75>]
        [0.56 rgb <0.30, 0.78, 0.18>]
        [1.00 rgb <0.12, 0.55, 0.12>]
      }
      scale 0.35
    }
    finish {
      ambient 0 diffuse 0.75 emission 0.25
      specular 0.9 roughness 0.004
      reflection { 0.02, 0.25 }
    }
  }
  rotate <0, 360*0.18*T, 0>
  rotate <23, 0, 0>
}

union {
  sphere { 0, OrbR material { GlassMat } }
  object { Globe }
  translate OrbPos
}

// ------------------------------------------------------------- bubbles -----
#declare BubbleTex = texture {
  pigment {
    agate
    agate_turb 0.7
    color_map {
      [0.00 rgbt <1.00, 0.55, 0.90, 0.90>]
      [0.25 rgbt <0.55, 1.00, 0.80, 0.93>]
      [0.50 rgbt <0.45, 0.80, 1.00, 0.92>]
      [0.75 rgbt <1.00, 0.95, 0.55, 0.93>]
      [1.00 rgbt <1.00, 0.55, 0.90, 0.90>]
    }
    scale 0.35
  }
  finish {
    ambient 0 diffuse 0.18
    specular 1.5 roughness 0.0008
    reflection { 0.015, 0.75 falloff 2.2 }
    irid { 0.30 thickness 0.35 turbulence 0.6 }
  }
}

#declare R = seed(2007);
#for (i, 0, 16)
  #local Rad   = 0.10 + 0.42*pow(rand(R), 1.6);
  #local X0    = -5.5 + 11.5*rand(R);
  #local Z0    = -4.0 + 10.0*rand(R);
  #local Y0    =  0.3 +  4.2*rand(R);
  #local Speed =  0.25 + 0.35*rand(R);        // units per second
  #local Ph    = rand(R);
  #local Spin  = rand(R)*360;
  #local P = < X0 + 0.10*sin(TAU*(T*1.2 + Ph)),
               Y0 + Speed*3*T,
               Z0 + 0.08*cos(TAU*(T*0.9 + Ph)) >;
  sphere {
    0, 1
    texture { BubbleTex rotate Spin*y translate Ph*7 }
    interior { ior 1.0 }
    scale <Rad, Rad*(1 + 0.04*sin(TAU*(T*2 + Ph))), Rad>
    translate P
    no_shadow
  }
#end

// -------------------------------------------------------- aurora ribbons ---
#macro Ribbon(N, Amp, Freq, Phase, Width, Y0, Slope, Z0, Twist, Col, Glow)
  mesh2 {
    vertex_vectors {
      2*(N+1)
      #for (i, 0, N)
        #local u  = i/N;
        #local X  = -15 + 30*u;
        #local Yc = Y0 + Slope*(u - 0.5) + Amp*sin(TAU*(Freq*u + Phase));
        #local Zc = Z0 + 2.2*cos(TAU*(0.6*u + Phase*0.5));
        #local W  = Width*(0.30 + 0.70*sin(pi*u));
        #local A  = Twist*sin(TAU*(0.7*u + Phase));
        #local Off = <0, W*cos(A), W*sin(A)>;
        , <X, Yc, Zc> - Off, <X, Yc, Zc> + Off
      #end
    }
    uv_vectors {
      2*(N+1)
      #for (i, 0, N)
        , <i/N, 0>, <i/N, 1>
      #end
    }
    face_indices {
      2*N
      #for (i, 0, N-1)
        , <2*i, 2*i+1, 2*i+2>, <2*i+1, 2*i+3, 2*i+2>
      #end
    }
    texture {
      uv_mapping
      pigment {
        // soft across the width, fading at both ends, with a pulse of light
        // travelling along the ribbon
        function {
          pow(sin(pi*y), 1.6)
          * pow(sin(pi*x), 0.9)
          * (0.65 + 0.35*sin(TAU*(x*1.5 - T*1.2 + Phase)))
        }
        color_map {
          [0.00 rgbt <Col.x, Col.y, Col.z, 1.00>]
          [0.35 rgbt <Col.x, Col.y, Col.z, 0.72>]
          [0.80 rgbt <(Col.x+1)/2, (Col.y+1)/2, (Col.z+1)/2, 0.35>]
          [1.00 rgbt <1, 1, 1, 0.15>]
        }
      }
      finish { ambient 0 diffuse 0 emission Glow }
    }
    no_shadow
  }
#end

#declare RP = T*0.22;   // ribbons slither over the clip
Ribbon(160, 0.85, 0.85, 0.10 + RP, 0.60, 4.6,  2.2, 9.0, 0.9, <0.55, 0.95, 1.00>, 1.25)
Ribbon(160, 0.70, 1.05, 0.42 + RP, 0.38, 5.4,  1.6, 11.5, 1.1, <0.60, 1.00, 0.55>, 1.10)
Ribbon(160, 0.55, 0.70, 0.78 + RP, 0.26, 3.9,  2.8, 8.0, 0.7, <0.85, 1.00, 1.00>, 1.35)

// -------------------------------------------------------------- bokeh ------
// a few soft out-of-focus light discs drifting near the lens
#declare RB = seed(42);
#for (i, 0, 9)
  #local Bp = < -4.5 + 9*rand(RB), 0.8 + 4.2*rand(RB), -3.5 + 4*rand(RB) >
              + <0.12, 0.25, 0>*T*(0.5 + rand(RB));
  #local Br = 0.10 + 0.22*rand(RB);
  #local Bc = <0.75 + 0.25*rand(RB), 0.95, 1>;
  disc {
    0, y, 1
    texture {
      pigment {
        spherical
        color_map {
          [0.00 rgbt <Bc.x, Bc.y, Bc.z, 1.00>]
          [0.06 rgbt <1, 1, 1, 0.70>]
          [0.16 rgbt <Bc.x, Bc.y, Bc.z, 0.88>]
          [1.00 rgbt <Bc.x, Bc.y, Bc.z, 0.82>]
        }
      }
      finish { ambient 0 diffuse 0 emission 1.0 }
    }
    scale Br
    Point_At_Trans(vnormalize(CamPos - Bp))
    translate Bp
    no_shadow no_reflection
  }
#end
