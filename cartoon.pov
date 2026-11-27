// =============================================================================
//  "Bloop's Morning Hop" — a 10-second toon demo for POV-Ray 3.8 (headless CLI)
//
//  Cel shading without any light source:
//    * slope pattern  -> hard light/base/shadow bands from a fixed light direction
//    * aoi pattern    -> black ink outline where a surface turns away from the eye
//    * emission 1     -> colours come out flat, exactly as painted
//
//  clock runs 0 .. 239/240; S is the time in seconds (0 .. 10) at 24 fps.
// =============================================================================
#version 3.8;

#include "transforms.inc"

#declare S   = clock*10;
#declare TAU = 2*pi;

global_settings { assumed_gamma 1.0 max_trace_level 8 }

// ------------------------------------------------------------- helpers ------
#declare Ink      = <0.13, 0.08, 0.17>;
#declare LightDir = vnormalize(<-0.55, 0.75, -0.45>);
#declare GroundR  = 60;

#macro Clamp01(V) min(1, max(0, V)) #end

#macro Smooth(A, B, V)          // smoothstep from A to B
  #local _t = Clamp01((V - A)/(B - A));
  (_t*_t*(3 - 2*_t))
#end

#macro GroundY(X, Z) (sqrt(GroundR*GroundR - X*X - Z*Z) - GroundR) #end

// shadow tone: darker AND more saturated (power curve), nudged cool,
// so orange -> red-orange and yellow -> gold instead of muddy brown/olive
#macro Shade(B)
  (<pow(B.x, 1.6), pow(B.y, 1.6), pow(B.z, 1.6)>*0.85*<0.92, 0.95, 1.08>)
#end

// three hard tone bands driven by the surface normal vs. the light direction
// (Hi = where the highlight band starts; >= 1 means no highlight)
#macro ToonBody(Base, Hi)
  #local Sh = Shade(Base);
  #local Lt = Base;
  #if (Hi < 1) #local Lt = Base + (<1, 1, 1> - Base)*0.40; #end
  slope { LightDir }
  color_map {
    [0.00 color srgb Sh]
    [0.50 color srgb Sh]
    [0.50 color srgb Base]
    [min(Hi, 1) color srgb Base]
    [min(Hi, 1) color srgb Lt]
    [1.00 color srgb Lt]
  }
#end

#declare InkPig = pigment { color srgb Ink }

// F ~ outline width as a fraction of the object's radius
// (aoi = acos(N.D)/pi: 1 facing the eye, 0.5 at the silhouette)
#macro ToonHi(Base, F, Hi)
  #local Th = 1 - asin(1 - F)/pi;
  #local TP = pigment { ToonBody(Base, Hi) }
  texture {
    pigment {
      aoi
      pigment_map {
        [0.0 InkPig]
        [Th  InkPig]
        [Th  TP]
        [1.0 TP]
      }
    }
    finish { ambient 0 diffuse 0 emission 1 }
  }
#end

#macro Toon(Base, F) ToonHi(Base, F, 0.84) #end

#macro Flat(Base)
  texture { pigment { color srgb Base } finish { ambient 0 diffuse 0 emission 1 } }
#end

#macro Pop(Tau)                 // elastic pop-in, 0 before it starts
  select(Tau, 0, 0, 1 - exp(-6*Tau)*cos(14*Tau))
#end

// ------------------------------------------------------------ timeline -----
// hops: start s, end s, x from, x to, height
#declare Hops = array[8][5] {
  {0.0,  0.9, -8.0, -6.0, 1.0},
  {0.9,  1.8, -6.0, -4.0, 1.0},
  {1.8,  2.7, -4.0, -2.0, 1.0},
  {2.7,  3.6, -2.0,  0.0, 0.9},
  {6.2,  7.4,  0.0,  0.4, 2.0},    // the big happy jump
  {7.4,  8.3,  0.4,  2.7, 1.0},
  {8.3,  9.2,  2.7,  5.0, 1.0},
  {9.2, 10.1,  5.0,  7.3, 1.0}
}
#declare Contact = 0.18;          // share of each hop spent squashing on the ground

#declare CX = 0;  #declare CY = 0;
#declare Squash = 0;  #declare Stretch = 0;
#declare Spin = 0;  #declare Moving = 0;
#declare InHop = -1;

#for (i, 0, 7)
  #if (S >= Hops[i][0] & S < Hops[i][1])
    #declare InHop = i;
    #local p = (S - Hops[i][0])/(Hops[i][1] - Hops[i][0]);
    #if (p < Contact)
      #declare CX = Hops[i][2];
      #local k = p/Contact;
      #switch (i)
        #case (4) #declare Squash = 1 - k;            #break   // release the crouch
        #case (5) #declare Squash = 1.3*sin(pi*k);    #break   // big landing
        #else     #declare Squash = sin(pi*k);
      #end
    #else
      #local q = (p - Contact)/(1 - Contact);
      #declare CX = Hops[i][2] + (Hops[i][3] - Hops[i][2])*q;
      #declare CY = Hops[i][4]*4*q*(1 - q);
      #declare Stretch = 0.17*pow(abs(1 - 2*q), 2);
      #declare Moving = 1;
      #if (i = 4) #declare Spin = 360*Smooth(0.1, 0.9, q); #end
    #end
  #end
#end

#if (InHop = -1)                  // resting in the middle, 3.6 .. 6.2 s
  #declare CX = 0;
  #if (S < 3.95) #declare Squash = sin(pi*Clamp01((S - 3.6)/0.35)); #end
  #if (S > 5.75) #declare Squash = Smooth(5.75, 6.2, S); #end       // anticipation
#end

// facing: 3/4 profile while travelling, straight to camera while resting
#declare Profile = -55;
#declare Face = Profile;
#if (S >= 3.6 & S < 7.4) #declare Face = Profile*(1 - Smooth(3.6, 4.1, S)); #end
#if (S >= 7.4)          #declare Face = Profile*Smooth(7.4, 7.75, S); #end

// eyes: look ahead, then at us, up at the sun, at us, up while jumping
#declare SunLook = Smooth(4.9, 5.15, S) - Smooth(5.6, 5.85, S);
#declare LookX = 0.35*(1 - Smooth(3.6, 4.0, S)) + 0.35*Smooth(7.4, 7.7, S) - 0.85*SunLook;
#declare LookY = 0.85*SunLook + 0.6*(Smooth(6.0, 6.3, S) - Smooth(7.4, 7.7, S));

#macro BlinkAt(T0) Clamp01(abs(S - T0)/0.07) #end
#declare Blink = max(0.1, min(BlinkAt(1.35), min(BlinkAt(4.45), BlinkAt(5.95))));

#declare MouthOpen = Smooth(5.9, 6.25, S) - Smooth(7.5, 7.9, S);

#declare AntBack = 0.16*Moving + 0.10*Stretch;
#declare AntDrop = 0.14*Squash;
#declare AntWob  = 0.05*sin(TAU*S*2.3);

#declare SunWink = 1 - 0.9*(Smooth(5.15, 5.25, S) - Smooth(5.45, 5.55, S));

// -------------------------------------------------------------- camera -----
#declare CamX   = -1.2 + 2.6*Smooth(0.3, 9.7, S);
#declare CamPos = <CamX, 2.0, -11.5>;

camera {
  perspective
  location CamPos
  look_at  <CamX, 1.2, 0>
  right    x*image_width/image_height
  angle    50
}

// ----------------------------------------------------------------- sky -----
sky_sphere {
  pigment {
    gradient y
    color_map {
      [0.00 color srgb <0.74, 0.91, 1.00>]
      [0.22 color srgb <0.47, 0.77, 0.99>]
      [1.00 color srgb <0.28, 0.58, 0.95>]
    }
  }
}

// ------------------------------------------------------------- ground ------
#declare GroundCol = <0.42, 0.80, 0.27>;
sphere {
  <0, -GroundR, 0>, GroundR
  texture {
    pigment {
      aoi
      pigment_map {
        [0.000 InkPig]
        [0.512 InkPig]
        [0.512 color srgb GroundCol*<0.74, 0.82, 0.86>]
        [0.545 color srgb GroundCol*<0.74, 0.82, 0.86>]
        [0.545 color srgb GroundCol]
        [1.000 color srgb GroundCol]
      }
    }
    finish { ambient 0 diffuse 0 emission 1 }
  }
}

// far hills
#macro BgHill(Pos, Sc, Col, F)
  sphere { 0, 1 scale Sc translate Pos ToonHi(Col, F, 1.5) }   // matte: no highlight band
#end
BgHill(<  2, -8, 62>, <32, 11.5, 14>, <0.62, 0.85, 0.72>, 0.010)
BgHill(<-15, -6, 48>, <22, 10.0, 12>, <0.50, 0.80, 0.55>, 0.012)
BgHill(< 13, -5, 40>, <18,  9.0, 10>, <0.43, 0.76, 0.43>, 0.014)

// ----------------------------------------------------------------- sun -----
#declare SunPos = <-6.4, 5.0 + 0.08*sin(TAU*S*0.5), 14>;
#declare SunR   = 1.15;
union {
  sphere { 0, SunR Toon(<1.0, 0.86, 0.22>, 0.035) }
  #for (k, 0, 9)
    cone {
      <0, SunR*1.25, 0>, 0.26, <0, SunR*1.95, 0>, 0.0
      scale <1, 1, 0.35>
      rotate z*(k*36 + S*14)
      Toon(<1.0, 0.68, 0.18>, 0.12)
    }
  #end
  // face
  sphere { 0, 1 scale <0.10, 0.14, 0.05> translate <-0.36, 0.22, -1.06> Flat(Ink) }
  sphere { 0, 1 scale <0.10, 0.14*SunWink, 0.05> translate < 0.36, 0.22, -1.06> Flat(Ink) }
  sphere { 0, 1 scale <0.15, 0.09, 0.04> translate <-0.62, -0.10, -0.93> Flat(<1.0, 0.58, 0.42>) }
  sphere { 0, 1 scale <0.15, 0.09, 0.04> translate < 0.62, -0.10, -0.93> Flat(<1.0, 0.58, 0.42>) }
  intersection {
    torus { 0.32, 0.035 rotate x*90 }
    box { <-1, -1, -1>, <1, 0, 1> }
    translate <0, -0.08, -1.10>
    Flat(Ink)
  }
  Reorient_Trans(<0, 0, -1>, vnormalize(CamPos - SunPos))
  translate SunPos
}

// -------------------------------------------------------------- clouds -----
#macro Cloud(Pos, Sc)
  union {
    sphere { <-1.0,  0.00,  0.0>, 0.75 }
    sphere { <-0.2,  0.45,  0.0>, 0.95 }
    sphere { < 0.8,  0.25,  0.0>, 0.80 }
    sphere { < 1.6, -0.05,  0.0>, 0.55 }
    sphere { < 0.3, -0.25, -0.2>, 0.70 }
    Toon(<1, 1, 1>, 0.035)
    scale Sc
    translate Pos
  }
#end
Cloud(< -1.0 + 0.10*S, 6.2, 28>, 1.15)
Cloud(<  8.5 + 0.13*S, 5.3, 32>, 1.35)
Cloud(<-11.5 + 0.08*S, 4.8, 36>, 1.25)

// --------------------------------------------------------------- trees -----
#macro Tree(X, Z, H, Ph)
  union {
    cylinder { <0, -0.3, 0>, <0, H, 0>, 0.13 Toon(<0.58, 0.35, 0.19>, 0.2) }
    sphere { <-0.55, H + 0.25, 0.10>, 0.55 Toon(<0.20, 0.62, 0.24>, 0.045) }
    sphere { < 0.55, H + 0.30, 0.05>, 0.60 Toon(<0.20, 0.62, 0.24>, 0.045) }
    sphere { < 0.00, H + 0.60, -0.1>, 0.85 Toon(<0.20, 0.62, 0.24>, 0.030) }
    rotate z*2.5*sin(TAU*(S*0.45 + Ph))
    translate <X, GroundY(X, Z), Z>
  }
#end
Tree(-4.6, 3.6, 1.3, 0.1)
Tree( 3.9, 4.8, 1.6, 0.5)
Tree( 7.4, 2.0, 1.2, 0.8)
Tree(-8.8, 5.5, 1.5, 0.3)

// --------------------------------------------------------- grass tufts -----
#declare RG = seed(7);
#for (i, 0, 70)
  #local X  = -11 + 22*rand(RG);
  #local Z  = -4.5 + 10*rand(RG);
  #local Ry = -25 + 50*rand(RG);
  #if (abs(Z) > 0.5)
    union {
      cone { <-0.06, 0, 0>, 0.05,  <-0.13, 0.22, 0>, 0 }
      cone { < 0.00, 0, 0>, 0.055, < 0.00, 0.30, 0>, 0 }
      cone { < 0.06, 0, 0>, 0.05,  < 0.13, 0.20, 0>, 0 }
      Toon(<0.27, 0.64, 0.19>, 0.25)
      rotate y*Ry
      translate <X, GroundY(X, Z) - 0.02, Z>
    }
  #end
#end

// ------------------------------------------------------------- flowers -----
#declare PetalCols = array[4] {
  <1.00, 0.45, 0.65>, <1.00, 0.85, 0.25>, <0.75, 0.55, 1.00>, <1.00, 0.36, 0.30>
}
// pop time, x, z, colour
#declare Pops = array[9][4] {
  {1.00, -6.3, 0.9, 0},
  {1.90, -3.7, 1.2, 1},
  {2.80, -2.3, 0.8, 2},
  {3.70,  0.6, 1.1, 3},
  {7.50, -0.8, 0.8, 1},
  {7.56,  1.5, 1.0, 0},
  {7.62,  0.3, 1.9, 2},
  {8.40,  2.4, 1.0, 3},
  {9.30,  5.3, 0.8, 0}
}

#macro Flower(X, Z, Col, Sc)
  union {
    cylinder { 0, <0, 0.55, 0>, 0.03 Toon(<0.25, 0.65, 0.20>, 0.3) }
    sphere { 0, 1 scale <0.12, 0.04, 0.05> rotate z*30 translate <0.09, 0.18, 0>
             Toon(<0.25, 0.65, 0.20>, 0.15) }
    union {
      #for (k, 0, 5)
        sphere { <0.13, 0, 0>, 0.085 scale <1, 1, 0.5> rotate z*(k*60) Toon(Col, 0.12) }
      #end
      sphere { 0, 0.085 scale <1, 1, 0.7> translate z*-0.03 Toon(<1.0, 0.82, 0.20>, 0.12) }
      translate <0, 0.58, 0>
    }
    scale Sc
    rotate z*6*sin(TAU*(S*0.8 + X*0.3))
    translate <X, GroundY(X, Z), Z>
  }
#end

#for (i, 0, 8)
  #local Pp = Pop(S - Pops[i][0]);
  #if (Pp > 0.001)
    Flower(Pops[i][1], Pops[i][2], PetalCols[Pops[i][3]], Pp)
  #end
#end

// ---------------------------------------------------------- dust puffs -----
#declare Landings = array[7][2] {
  {0.9, -6.0}, {1.8, -4.0}, {2.7, -2.0}, {3.6, 0.0}, {7.4, 0.4}, {8.3, 2.7}, {9.2, 5.0}
}
#for (i, 0, 6)
  #local Tau = (S - Landings[i][0])/0.45;
  #if (Tau > 0 & Tau < 1)
    #local LX = Landings[i][1];
    #local Big = (i = 4 ? 1.5 : 1.0);
    #for (k, -1, 1, 2)
      sphere {
        0, 0.13*Big*(1 - Tau)
        translate <LX + k*(0.55 + 0.6*Tau)*Big, GroundY(LX, 0) + 0.08 + 0.15*Tau, -0.15>
        Toon(<1, 1, 1>, 0.12)
      }
    #end
  #end
#end

// ---------------------------------------------------------------- Bloop ----
#declare BodyCol = <1.00, 0.56, 0.16>;
#declare FootCol = <0.92, 0.38, 0.10>;

#macro Bloop()
  #local SY  = 1 + Stretch - 0.30*Squash;
  #local SXZ = 1/sqrt(SY);
  #local R   = 0.62;
  #local C   = <0, R, 0>;
  union {
    // body
    sphere { C, R Toon(BodyCol, 0.03) }

    // feet
    sphere { 0, 1 scale <0.19, 0.10, 0.26> translate <-0.26, 0.08, -0.12> Toon(FootCol, 0.08) }
    sphere { 0, 1 scale <0.19, 0.10, 0.26> translate < 0.26, 0.08, -0.12> Toon(FootCol, 0.08) }

    // eyes
    #for (k, -1, 1, 2)
      #local D  = vnormalize(<0.34*k, 0.32, -1>);
      #local EC = C + 0.54*D;
      union {
        sphere { 0, 1 scale <0.165, 0.215, 0.13> Toon(<1, 1, 1>, 0.10) }
        sphere { 0, 1 scale <0.085, 0.10, 0.05>
                 translate <LookX*0.075, LookY*0.095 - 0.01, -0.115> Flat(Ink) }
        sphere { 0, 0.028
                 translate <LookX*0.075 - 0.03, LookY*0.095 + 0.035, -0.16> Flat(<1, 1, 1>) }
        scale <1, Blink, 1>
        translate EC
      }
    #end

    // cheeks
    #for (k, -1, 1, 2)
      #local D = vnormalize(<0.62*k, -0.02, -0.78>);
      sphere { 0, 1 scale <0.10, 0.06, 0.03>
               Reorient_Trans(<0, 0, -1>, D)
               translate C + 0.61*D
               Flat(<1.0, 0.55, 0.60>) }
    #end

    // mouth
    #local MC = C + 0.6*vnormalize(<0, -0.2, -1>);
    #if (MouthOpen < 0.05)
      intersection {
        torus { 0.10, 0.022 rotate x*90 }
        box { <-1, -1, -1>, <1, 0, 1> }
        translate MC + <0, 0.04, -0.03>
        Flat(Ink)
      }
    #else
      intersection {
        sphere { 0, 1 scale <0.15, 0.15*MouthOpen + 0.02, 0.06> }
        box { <-1, -1, -1>, <1, 0, 1> }
        translate MC + <0, 0.05, -0.02>
        Flat(<0.38, 0.05, 0.12>)
      }
    #end

    // springy antenna
    #local Top = <0, 2*R - 0.04, 0>;
    #local Tip = Top + <AntWob,       0.42 - AntDrop,     AntBack>;
    #local Mid = Top + <AntWob*0.35,  0.22 - AntDrop*0.4, AntBack*0.3>;
    cylinder { Top - y*0.05, Mid, 0.028 Toon(FootCol, 0.3) }
    sphere   { Mid, 0.028 Toon(FootCol, 0.3) }
    cylinder { Mid, Tip, 0.028 Toon(FootCol, 0.3) }
    sphere   { Tip, 0.085 Toon(<1.0, 0.85, 0.20>, 0.10) }

    scale <SXZ, SY, SXZ>
    rotate y*(Face + Spin)
    translate <CX, GroundY(CX, 0) + CY, 0>
  }
#end

Bloop()

// soft contact shadow, shrinking while airborne
#declare GN = vnormalize(<CX, GroundY(CX, 0) + GroundR, 0>);
disc {
  <CX, GroundY(CX, 0), 0> + GN*0.02, GN, 0.55*(1 - 0.45*min(1, CY/2.0))
  texture { pigment { color srgbt <0.10, 0.35, 0.10, 0.45> } finish { ambient 0 diffuse 0 emission 1 } }
}

// ---------------------------------------------------------- star burst -----
#declare StarShape = prism {
  linear_sweep linear_spline 0, 1, 11,
  #for (k, 0, 10)
    #local rr = (mod(k, 2) = 0 ? 1 : 0.45);
    #local aa = radians(90 + k*36);
    <rr*cos(aa), rr*sin(aa)> #if (k < 10) , #end
  #end
}

#macro Star(P, Sz, Rot)
  union {
    object { StarShape scale <1.00, 0.05, 1.00> Flat(<1.0, 0.90, 0.25>) }
    object { StarShape scale <1.30, 0.05, 1.30> translate y*-0.06 Flat(Ink) }   // ink rim behind
    rotate x*-90
    scale Sz
    rotate z*Rot
    translate P
  }
#end

#if (S > 6.75 & S < 7.95)
  #local Tau = (S - 6.75)/1.2;
  #local SB  = <0.25, GroundY(0, 0) + 2.65, -0.4>;
  #for (k, 0, 5)
    #local Ang = radians(k*60 + 15);
    #local Pos = SB + <cos(Ang), sin(Ang), 0>*(0.6 + 1.9*Tau);
    Star(Pos, 0.2*pow(sin(pi*Tau), 0.6), Tau*220 + k*30)
  #end
#end
