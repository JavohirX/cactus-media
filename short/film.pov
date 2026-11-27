// =============================================================================
//  THE SEED  -  a 30-second toon short, rendered headless with POV-Ray 3.8
//
//  Look development (see the research notes):
//   * cel lighting from a real light: brilliance 0 turns diffuse into a hard
//     lit/unlit step, so we get two-tone shading AND real cast shadows
//   * shadow colours are hand-picked (cool, saturated), not just darker
//   * aoi pattern = ink outline; rim band on the edge facing the back light
//   * background objects use coloured, thinner lines; characters near-black
//   * painterly colour variation on large surfaces, haze for depth
//   * PASS=1 renders a depth pass (white surfaces through black fog) for DOF
//  All animation values come from anim/fNNNN.inc, written by anim.py.
// =============================================================================
#version 3.8;

#include "transforms.inc"
#include "functions.inc"

#include concat("anim/f", str(frame_number, -4, 0), ".inc")
#ifndef (PASS) #declare PASS = 0; #end

global_settings { assumed_gamma 1.0 max_trace_level 6 }

// ------------------------------------------------------------- helpers -----
#macro Lin(C) <pow(C.x, 2.2), pow(C.y, 2.2), pow(C.z, 2.2)> #end
#macro Mix(A, B, T) (A + (B - A)*(T)) #end
#macro Clamp01(V) min(1, max(0, V)) #end
#macro SStep(A, B, V)
  #local _t = Clamp01(((V) - (A))/((B) - (A)));
  (_t*_t*(3 - 2*_t))
#end

#declare T  = A_TIME;
#declare CT = A_CTIME;          // character/world time, stepped on twos
#declare M  = A_MOOD;           // 0 golden morning, 1 sunset

// ------------------------------------------------------- colour script -----
#declare SunDir    = vnormalize(<A_KEYX, A_KEYY, A_KEYZ>);     // each shot lit for its camera
#declare LightCol  = Mix(<1.00, 0.97, 0.88>, <1.05, 0.66, 0.42>, M);
#declare ShadeTint = Mix(<1.00, 1.00, 1.00>, <0.95, 0.62, 1.25>, M);   // violet sunset shadows
#declare ShadeAdd  = <0.045, 0.012, 0.085>*M;
#declare RimCol    = Lin(Mix(<1.00, 0.95, 0.78>, <1.00, 0.66, 0.36>, M));
#declare SkyZen    = Lin(Mix(<0.30, 0.56, 0.90>, <0.20, 0.20, 0.50>, M));
#declare SkyMid    = Lin(Mix(<0.58, 0.78, 0.95>, <0.80, 0.42, 0.50>, M));
#declare SkyHor    = Lin(Mix(<0.96, 0.92, 0.80>, <1.00, 0.70, 0.42>, M));
#declare HazeCol   = Lin(Mix(<0.86, 0.90, 0.92>, <0.98, 0.66, 0.50>, M));

#declare CamPos  = <A_CAMX, A_CAMY, A_CAMZ>;
#declare CamLook = <A_LOOKX, A_LOOKY, A_LOOKZ>;
#declare HiDir   = vnormalize(SunDir + vnormalize(CamPos - CamLook));
#declare ViewDir = vnormalize(CamLook - CamPos);
#declare RimDir  = vnormalize(Mix(ViewDir + y*0.55 - <SunDir.x, 0, SunDir.z>*0.7, SunDir, M));

// --------------------------------------------------------------- shading ---
#declare WhiteTex = texture { pigment { rgb 1 } finish { ambient 0 diffuse 0 emission 1 } }

// lit / shadow colours (linear). Lit = Shd + P*Light, Shd = emission*P.
#macro CelTex(Lit, Shd)
  #if (PASS = 1) texture { WhiteTex } #else
    #local Sh = Shd*ShadeTint + ShadeAdd;
    #local P = <max(Lit.x - Shd.x, 0.004), max(Lit.y - Shd.y, 0.004), max(Lit.z - Shd.z, 0.004)>;
    texture {
      pigment { rgb P }
      finish { ambient 0 diffuse 1 brilliance 0.001 emission rgb <Sh.x/P.x, Sh.y/P.y, Sh.z/P.z> }
    }
  #end
#end

// painterly variant: low-frequency hue/value patches like a painted background
#macro CelTexV(Lit, Shd, Var, Sc)
  #if (PASS = 1) texture { WhiteTex } #else
    #local Sh = Shd*ShadeTint + ShadeAdd;
    #local P = <max(Lit.x - Shd.x, 0.004), max(Lit.y - Shd.y, 0.004), max(Lit.z - Shd.z, 0.004)>;
    texture {
      pigment {
        bozo turbulence 0.7 octaves 4 lambda 2.4
        color_map {
          [0.0 rgb P*<1 - Var, 1 - Var*0.55, 1 - Var*0.15>]
          [0.5 rgb P]
          [1.0 rgb P*<1 + Var*0.25, 1 + Var*0.55, 1 - Var*0.25>]
        }
        scale Sc
      }
      finish { ambient 0 diffuse 1 brilliance 0.001 emission rgb <Sh.x/P.x, Sh.y/P.y, Sh.z/P.z> }
    }
  #end
#end

#macro FlatTex(C)
  #if (PASS = 1) texture { WhiteTex } #else
    texture { pigment { rgb C } finish { ambient 0 diffuse 0 emission 1 } }
  #end
#end

// ink outline (aoi) + rim band facing the back light + optional highlight
#macro ToonCore(TBase, Lit, Shd, Ink, F, Rim, Hi)
  #if (PASS = 1) texture { WhiteTex } #else
    #local TB = TBase
    #if (Hi > 0)
      #local THi = CelTex(Lit + (<1, 1, 1> - Lit)*0.32*Hi, Shd)
      #local TB = texture { slope { HiDir } texture_map { [0 TBase] [0.945 TBase] [0.945 THi] [1 THi] } }
    #end
    #local TI = texture { pigment { rgb Ink } finish { ambient 0 diffuse 0 emission 1 } }
    #local Th = 1 - asin(1 - F)/pi;
    #if (Rim > 0)
      #local TR  = texture { pigment { rgb Mix(Shd*ShadeTint, RimCol, Rim) } finish { ambient 0 diffuse 0 emission 1 } }
      #local TRZ = texture { slope { RimDir } texture_map { [0 TB] [0.64 TB] [0.64 TR] [1 TR] } }
      #local ThR = 1 - asin(1 - min(0.9, F*2.8))/pi;
      texture { aoi texture_map { [0 TI] [Th TI] [Th TRZ] [ThR TRZ] [ThR TB] [1 TB] } }
    #else
      texture { aoi texture_map { [0 TI] [Th TI] [Th TB] [1 TB] } }
    #end
  #end
#end

#macro Toon(Lit, Shd, Ink, F, Rim, Hi)
  #local T0 = CelTex(Lit, Shd)
  ToonCore(T0, Lit, Shd, Ink, F, Rim, Hi)
#end

#macro ToonV(Lit, Shd, Ink, F, Rim, Var, Sc)
  #local T0 = CelTexV(Lit, Shd, Var, Sc)
  ToonCore(T0, Lit, Shd, Ink, F, Rim, 0)
#end

// --------------------------------------------------------------- palette ---
#declare InkC     = Lin(<0.16, 0.07, 0.11>);
#declare BodyLit  = Lin(<1.00, 0.60, 0.20>);
#declare BodyShd  = Lin(<0.80, 0.30, 0.24>);
#declare FootLit  = Lin(<0.93, 0.42, 0.15>);
#declare FootShd  = Lin(<0.66, 0.20, 0.20>);
#declare EyeLit   = Lin(<0.99, 0.98, 0.95>);
#declare EyeShd   = Lin(<0.72, 0.74, 0.88>);
#declare GrassLit = Lin(<0.58, 0.80, 0.32>);
#declare GrassShd = Lin(<0.22, 0.46, 0.38>);
#declare DirtLit  = Lin(<0.88, 0.74, 0.52>);
#declare DirtShd  = Lin(<0.56, 0.42, 0.44>);
#declare LeafLit  = Lin(<0.42, 0.72, 0.26>);
#declare LeafShd  = Lin(<0.13, 0.37, 0.32>);
#declare LeafInk  = Lin(<0.07, 0.20, 0.16>);
#declare BarkLit  = Lin(<0.62, 0.44, 0.30>);
#declare BarkShd  = Lin(<0.34, 0.22, 0.27>);
#declare BarkInk  = Lin(<0.18, 0.10, 0.10>);
#declare StemLit  = Lin(<0.50, 0.78, 0.30>);
#declare StemShd  = Lin(<0.20, 0.45, 0.32>);
#declare PetalLit = Lin(<1.00, 0.70, 0.76>);
#declare PetalShd = Lin(<0.78, 0.40, 0.60>);
#declare PetalInk = Lin(<0.45, 0.12, 0.25>);
#declare GoldLit  = Lin(<1.00, 0.86, 0.38>);
#declare GoldShd  = Lin(<0.95, 0.55, 0.26>);

// ----------------------------------------------------------------- camera --
camera {
  perspective
  location CamPos
  look_at  CamLook
  right    x*image_width/image_height
  angle    A_FOV
}

#if (PASS = 0)
  light_source { SunDir*800 color rgb LightCol parallel point_at <0, 0, 0> }

  sky_sphere {
    pigment {
      gradient y
      color_map {
        [0.00 rgb SkyHor]
        [0.10 rgb SkyMid]
        [0.45 rgb SkyZen]
        [1.00 rgb SkyZen]
      }
    }
    pigment {          // sun disc + glow (only visible when the sun is in frame)
      spherical
      color_map {
        [0.00 rgbt <1, 1, 1, 1>]
        [0.55 rgbt <SkyHor.x*1.2, SkyHor.y*1.1, SkyHor.z, 0.55>]
        [0.93 rgbt <1.4, 1.2, 0.9, 0.0>]
        [1.00 rgbt <2.2, 1.9, 1.5, 0.0>]
      }
      scale 0.42
      translate SunDir
    }
  }
  fog { fog_type 2 distance 95 + 70*M color rgb HazeCol fog_offset 0.5 fog_alt 6 up y }
#else
  background { rgb 0 }
  fog { fog_type 1 distance 25 color rgb 0 }      // depth = -25*ln(value)
#end

// ----------------------------------------------------------------- ground --
#declare SeedP = <1.5, 0, 0.8>;
#declare fPathD = function(x, z) {
  abs(z - (0.35 + 0.17*(x + 0.8) + 0.25*sin(0.5*x))) + max(0, x - 0.9)*2.5
}
#declare TGrass = CelTexV(GrassLit, GrassShd, 0.28, <3.0, 1, 2.0>)
#declare TDirt  = CelTexV(DirtLit, DirtShd, 0.18, <1.2, 1, 0.8>)

plane {
  y, 0
  texture {
    function { min(1, max(0, (fPathD(x, z) - 0.34 + 0.26*(f_noise3d(x*2.4, 0, z*2.4) - 0.5))*2 + 0.5)) }
    texture_map { [0.5 TDirt] [0.5 TGrass] }
  }
}

// far mountains and midground hills (fog does the aerial perspective)
#macro Hill(P, Sc, Lit, Shd)
  sphere { 0, 1 scale Sc translate P
    ToonV(Lit, Shd, Shd*0.55, 0.006, 0.6, 0.22, <6, 3, 6>) }
#end
Hill(< -60, -18, 230>, <90, 60, 40>, Lin(<0.56, 0.66, 0.80>), Lin(<0.40, 0.45, 0.66>))
Hill(<  70, -25, 260>, <110, 70, 40>, Lin(<0.58, 0.66, 0.82>), Lin(<0.42, 0.46, 0.68>))
Hill(<  10, -20, 170>, <80, 38, 30>, Lin(<0.52, 0.68, 0.70>), Lin(<0.34, 0.46, 0.58>))
Hill(< -32, -6, 58>, <34, 11, 16>, Lin(<0.50, 0.76, 0.36>), Lin(<0.25, 0.48, 0.42>))
Hill(<  26, -7, 46>, <30, 10.5, 14>, Lin(<0.54, 0.78, 0.34>), Lin(<0.26, 0.50, 0.40>))
Hill(<   2, -9, 80>, <44, 13, 18>, Lin(<0.52, 0.76, 0.42>), Lin(<0.28, 0.50, 0.46>))

// ----------------------------------------------------------------- clouds --
#macro Cloud(P, Sc)
  union {
    sphere { <-1.6, 0.0, 0>, 1.2 }
    sphere { <-0.4, 0.7, 0>, 1.6 }
    sphere { < 1.0, 0.45, 0.2>, 1.35 }
    sphere { < 2.2, 0.0, 0>, 1.0 }
    sphere { < 0.3, -0.2, -0.4>, 1.2 }
    ToonV(Lin(<1.0, 0.97, 0.92>), Lin(<0.74, 0.76, 0.92>), Lin(<0.62, 0.64, 0.82>), 0.012, 0.5, 0.06, 2)
    scale Sc
    translate P + x*CT*0.08
    no_shadow
  }
#end
Cloud(<-38, 22, 120>, 3.6)
Cloud(< 10, 26, 150>, 4.6)
Cloud(< 48, 19, 110>, 3.2)
Cloud(<-12, 15, 95>, 2.4)
Cloud(< 70, 30, 170>, 5.0)

// ------------------------------------------------------------------ trees --
#macro Tree(P, H, Sz, Sd)
  #local RS = seed(Sd);
  union {
    cone { <0, -0.3, 0>, 0.20*Sz, <0.08*Sz, H, 0>, 0.11*Sz
      ToonV(BarkLit, BarkShd, BarkInk, 0.16, 0.7, 0.2, 0.4) }
    #for (k, 0, 7)
      #local A  = k*47 + rand(RS)*30;
      #local RR = (0.55 + 0.45*rand(RS))*Sz;
      #local CP = <cos(radians(A))*0.75*Sz*rand(RS), H + 0.35*Sz + rand(RS)*1.0*Sz, sin(radians(A))*0.75*Sz*rand(RS)>;
      sphere { CP, RR ToonV(LeafLit, LeafShd, LeafInk, 0.022, 0.7, 0.2, 0.6) }
    #end
    rotate z*0.8*sin(CT*0.9 + Sd)
    translate P
  }
#end
Tree(< -7.6, 0,  6.0>, 2.3, 1.55, 11)
Tree(<-11.5, 0,  2.2>, 2.0, 1.35, 12)
Tree(<  4.8, 0,  7.6>, 2.5, 1.70, 13)
Tree(<  8.6, 0,  3.2>, 1.9, 1.30, 14)
Tree(< -4.0, 0, 12.5>, 2.4, 1.50, 15)
Tree(< 13.0, 0, 11.0>, 2.6, 1.80, 16)
Tree(< -18., 0,  9.0>, 2.6, 1.90, 17)
Tree(< 18.0, 0,  4.0>, 2.2, 1.60, 18)

// bushes
#macro Bush(P, Sz, Sd)
  #local RS = seed(Sd);
  union {
    #for (k, 0, 3)
      sphere { <(rand(RS) - 0.5)*1.2*Sz, 0.25*Sz + rand(RS)*0.2*Sz, (rand(RS) - 0.5)*0.8*Sz>, (0.35 + 0.25*rand(RS))*Sz
        ToonV(Lin(<0.46, 0.74, 0.30>), Lin(<0.16, 0.40, 0.34>), LeafInk, 0.05, 0.7, 0.2, 0.4) }
    #end
    translate P
  }
#end
Bush(<-5.6, 0, 4.2>, 1.0, 21)
Bush(<-9.4, 0, 4.6>, 1.2, 22)
Bush(< 3.4, 0, 5.4>, 1.1, 23)
Bush(< 6.6, 0, 5.8>, 0.9, 24)
Bush(<-2.4, 0, 6.8>, 0.8, 25)
Bush(<-13., 0, 0.8>, 1.1, 26)

// rocks
#macro Rock(P, Sc, Ry)
  sphere { 0, 1 scale Sc rotate y*Ry translate P
    Toon(Lin(<0.80, 0.78, 0.82>), Lin(<0.48, 0.46, 0.60>), Lin(<0.25, 0.22, 0.32>), 0.06, 0.8, 0) }
#end
Rock(<-3.4, 0, 1.4>, <0.34, 0.22, 0.26>, 20)
Rock(<-3.0, 0, 1.7>, <0.16, 0.10, 0.14>, 50)
Rock(< 2.9, 0, 1.9>, <0.28, 0.17, 0.22>, -15)
Rock(<-6.8, 0, -1.9>, <0.26, 0.16, 0.20>, 70)

// ------------------------------------------------------- grass + flowers ---
#declare TuftTex = ToonV(Lin(<0.50, 0.76, 0.28>), Lin(<0.18, 0.44, 0.34>), LeafInk, 0.22, 0.6, 0.15, 0.3)
#macro Tuft(X, Z, S, Ry, Ph)
  union {
    cone { <-0.05, 0, 0>, 0.045, <-0.13, 0.24, 0>, 0 }
    cone { < 0.00, 0, 0>, 0.050, < 0.01, 0.33, 0>, 0 }
    cone { < 0.05, 0, 0>, 0.045, < 0.14, 0.22, 0>, 0 }
    texture { TuftTex }
    rotate z*(5*sin(CT*2.1 + X*0.6 + Ph) + 3)
    scale S
    rotate y*Ry
    translate <X, -0.01, Z>
  }
#end

#declare PetalCols = array[4][2] {
  {<1.00, 0.98, 0.94>, <0.74, 0.72, 0.88>},
  {<1.00, 0.86, 0.32>, <0.86, 0.52, 0.30>},
  {<1.00, 0.62, 0.72>, <0.74, 0.34, 0.56>},
  {<0.74, 0.64, 1.00>, <0.48, 0.38, 0.78>}
}
#macro Flower(X, Z, S, Ci, Ph)
  #local PL = Lin(PetalCols[Ci][0]);
  #local PS = Lin(PetalCols[Ci][1]);
  union {
    cylinder { 0, <0, 0.32, 0>, 0.016 Toon(StemLit, StemShd, LeafInk, 0.3, 0, 0) }
    union {
      #for (k, 0, 4)
        sphere { <0.065, 0, 0>, 0.05 scale <1, 1, 0.45> rotate z*(k*72) Toon(PL, PS, PS*0.4, 0.15, 0.6, 0) }
      #end
      sphere { 0, 0.04 scale <1, 1, 0.7> translate z*-0.02 Toon(GoldLit, GoldShd, PS*0.4, 0.15, 0, 0) }
      rotate x*-15
      translate y*0.33
    }
    rotate z*(6*sin(CT*1.8 + X*0.5 + Ph))
    scale S
    translate <X, 0, Z>
  }
#end

#declare RG = seed(1234);
#for (i, 0, 520)
  #local X = -16 + 26*rand(RG);
  #local Z = -9 + 22*rand(RG);
  #local S = 0.8 + 0.7*rand(RG);
  #local Ry = rand(RG)*360;
  #local Ph = rand(RG)*6.28;
  #local OnPath = (fPathD(X, Z) < 0.42);
  #local InStage = (X > -1.4 & X < 2.5 & Z > -0.7 & Z < 1.8);
  #if (!OnPath & !InStage)
    Tuft(X, Z, S, Ry, Ph)
  #end
#end
#declare RF = seed(99);
#for (i, 0, 110)
  #local X = -15 + 24*rand(RF);
  #local Z = -8 + 19*rand(RF);
  #local Ci = floor(rand(RF)*4);
  #local S = 0.9 + 0.5*rand(RF);
  #local Ph = rand(RF)*6.28;
  #if (fPathD(X, Z) > 0.5 & !(X > -1.4 & X < 2.5 & Z > -0.7 & Z < 1.8))
    Flower(X, Z, S, Ci, Ph)
  #end
#end
// a few hero tufts framing the close-up (shot 3 only: elsewhere they block the action)
#if (A_SHOT = 3)
  Tuft(2.25, 0.05, 1.5, 30, 0.3)
  Tuft(2.05, -0.35, 1.2, 80, 1.3)
  Flower(2.35, -0.25, 1.1, 0, 0.5)
#end
Tuft(-0.9, 1.4, 1.3, 10, 2.0)
Flower(-0.4, 1.5, 1.0, 3, 1.5)

// --------------------------------------------------------------- the seed --
#macro SeedObj()
  union {
    sphere { <0, 0.065, 0>, 0.065 }
    cone { <0, 0.09, 0>, 0.056, <0, 0.21, 0>, 0.0 }
    Toon(GoldLit*1.15, GoldShd, InkC, 0.16, 1, 1)
  }
#end

#macro Glint(P, Amt)
  #if (PASS = 0 & Amt > 0.01)
    union {
      sphere { 0, 1 scale <0.26, 0.022, 0.01> }
      sphere { 0, 1 scale <0.022, 0.26, 0.01> }
      sphere { 0, 1 scale <0.12, 0.012, 0.01> rotate z*45 }
      sphere { 0, 1 scale <0.12, 0.012, 0.01> rotate z*-45 }
      texture { pigment { rgb <2.4, 2.1, 1.4> } finish { ambient 0 diffuse 0 emission 1 } }
      rotate z*CT*35
      scale Amt*(0.8 + 0.25*sin(CT*9))
      Reorient_Trans(<0, 0, -1>, vnormalize(CamPos - P))
      translate P
      no_shadow
    }
  #end
#end

#if (A_SEED < 0.5)
  object { SeedObj() rotate z*70 translate SeedP + <0, 0.065, 0> }
  Glint(SeedP + <0, 0.14, 0>, A_GLINT)
#end

// mound
#if (A_MOUND > 0.01)
  sphere { 0, 1
    scale <0.30, 0.24*A_MOUND + 0.14*A_BULGE, 0.27>*(0.6 + 0.4*min(1, A_MOUND))
    translate SeedP + x*0.025*A_BULGE*sin(T*90)
    ToonV(DirtLit, DirtShd, Lin(<0.30, 0.20, 0.20>), 0.06, 0.8, 0.2, 0.2)
  }
#end

// -------------------------------------------------------------- the plant --
#declare PH = A_PLANT;
#if (PH > 0.01)
  #declare PB  = SeedP;
  #declare StR = 0.045 + 0.065*min(1, PH/4);
  #declare FSc = 1 + 0.22*max(0, PH - 1.15);
  #declare Sw  = 0.05*sin(CT*1.6)*min(1, PH/2);
  #declare Top = PB + <0, PH, 0>;
  sphere_sweep {
    cubic_spline 6,
    PB - y*0.3, StR*1.3,
    PB, StR*1.3,
    PB + <Sw + 0.015*PH, PH*0.34, 0>, StR*1.05,
    PB + <-Sw - 0.01*PH, PH*0.68, 0.02>, StR*0.95,
    Top, StR*0.9,
    Top + y*0.3, StR*0.9
    Toon(StemLit, StemShd, LeafInk, 0.24, 1, 0)
  }
  // leaves (lens shapes), more of them as it grows
  #declare NLeaf = min(5, 2 + floor(max(0, PH - 1.2)/1.2));
  #for (k, 0, NLeaf - 1)
    #local Fr = (k = 0 ? 0.28 : (k = 1 ? 0.52 : 0.2 + k*0.15));
    #local LS = A_LEAF*(0.75 + 0.12*PH);
    intersection {
      sphere { <0, 0, -0.6>, 0.75 }
      sphere { <0, 0,  0.6>, 0.75 }
      scale <0.5, 0.07, 1>
      translate x*0.22
      rotate z*(28 + 6*sin(CT*1.9 + k))
      scale LS
      rotate y*(k*137 + 20)
      translate PB + <0, PH*Fr, 0>
      Toon(LeafLit, LeafShd, LeafInk, 0.12, 1, 0)
    }
  #end
  // the flower: closed petals form the bud, then they open with a stagger
  #declare FS = A_BUD;
  #if (FS > 0.01)
    union {
      #for (i, 0, 8)
        #local Op = Clamp01(A_POPEN*1.55 - i*0.065);
        #local Op = Op*Op*(3 - 2*Op);
        #local Tilt = 6 + 74*Op;
        sphere { 0, 1
          scale <0.14, 0.045, 0.42>
          translate z*0.34
          rotate x*(-90 + Tilt)
          rotate y*(i*40 + 10)
          Toon(PetalLit, PetalShd, PetalInk, 0.07, 1, 0.6)
        }
      #end
      #if (A_POPEN > 0.05)
        sphere { 0, 1 scale <0.27, 0.09, 0.27>*SStep(0.05, 0.6, A_POPEN) translate y*0.07
          Toon(GoldLit*(1 + 1.4*A_GLOW), GoldShd*(1 + 1.2*A_GLOW), PetalInk, 0.05, 1, 1) }
      #end
      scale FS*FSc
      translate Top + y*0.15*FSc
    }
  #end
#end

// pollen motes drifting up around the flower (the glow itself is bloom in post)
#if (PASS = 0 & PH > 0.01 & (A_GLOW > 0.05 | M > 0.5))
  #declare RP = seed(7);
  #for (i, 0, 34)
    #local Ph = rand(RP);
    #local Bp = SeedP + <(rand(RP) - 0.5)*2.8, PH*0.75 + (rand(RP) - 0.4)*2.0*FSc, (rand(RP) - 0.5)*2.4>;
    #local Mp = Bp + <0.3*sin(CT*0.8 + Ph*20), mod(CT*0.16 + Ph, 1)*1.4, 0.25*cos(CT*0.7 + Ph*13)>;
    sphere { Mp, 0.012 + 0.012*rand(RP)
      texture { pigment { rgb <2.2, 1.6, 0.7> } finish { ambient 0 diffuse 0 emission 1 } }
      no_shadow
    }
  #end
#end

// -------------------------------------------------------------- butterfly --
#if (T < 9)
  #declare BfP = <-2.6 + 1.8*sin(CT*0.55), 1.45 + 0.35*sin(CT*1.9), 1.4 + 1.2*cos(CT*0.42)>;
  #declare Flap = 55*sin(CT*2*pi*5);
  union {
    sphere { 0, 1 scale <0.02, 0.02, 0.09> Toon(Lin(<0.3, 0.2, 0.25>), Lin(<0.15, 0.1, 0.15>), InkC, 0.3, 0, 0) }
    #for (s, -1, 1, 2)
      union {
        sphere { <0.11, 0, -0.03>, 0.1 scale <1, 0.12, 1> }
        sphere { <0.08, 0, 0.07>, 0.065 scale <1, 0.12, 1> }
        Toon(Lin(<1.00, 0.84, 0.30>), Lin(<0.90, 0.48, 0.30>), InkC, 0.12, 0.6, 0)
        scale <s, 1, 1>
        rotate z*s*Flap
      }
    #end
    rotate y*(CT*40)
    scale 1.5
    translate BfP
  }
#end

// ================================================================== BLOOP ==
#declare SY  = max(0.35, 1 + A_SQ);
#declare SXZ = 1/sqrt(SY);
#declare BR  = 0.62;
#declare BC  = <0, BR, 0>;
#declare LidL = Clamp01(max(A_LID + A_LIDL, A_BLINK));
#declare LidR = Clamp01(max(A_LID + A_LIDR, A_BLINK));

#macro Eye(s, Lid, BrowH, BrowT)
  #local D  = vnormalize(<0.34*s, 0.30, -1>);
  #local EC = BC + 0.545*D;
  #local EX = A_EYEX*0.068;
  #local EY = A_EYEY*0.085;
  #local LS = <0.178, 0.229, 0.165>;
  union {
    sphere { 0, 1 scale <0.165, 0.215, 0.13> Toon(EyeLit, EyeShd, InkC, 0.10, 0, 0) }
    // iris, pupil, catchlights
    sphere { 0, 1 scale <0.088, 0.098, 0.035> translate <EX, EY, -0.097>
      Toon(Lin(<0.42, 0.22, 0.10>), Lin(<0.22, 0.10, 0.08>), InkC, 0.25, 0, 0) }
    sphere { 0, 1 scale <0.058, 0.064, 0.035>*A_PUP translate <EX, EY, -0.103> FlatTex(Lin(<0.05, 0.02, 0.04>)) }
    #if (PASS = 0)
      sphere { 0, 1 scale <0.030, 0.034, 0.012> translate <EX - 0.034, EY + 0.040, -0.136> FlatTex(<1.3, 1.3, 1.25>) no_shadow }
      sphere { 0, 1 scale <0.013, 0.015, 0.010> translate <EX + 0.030, EY - 0.032, -0.134> FlatTex(<1.1, 1.1, 1.1>) no_shadow }
    #end
    // upper lid (body coloured, ink lash line on the cut)
    #if (Lid > 0.01)
      #local Hc = LS.y*(1 - 2*Lid);
      intersection {
        sphere { 0, 1 scale LS Toon(BodyLit, BodyShd, InkC, 0.09, 0, 0) }
        plane { -y, -Hc rotate z*(s*BrowT*-9) FlatTex(InkC) }
      }
    #end
    // lower lid for smiling eyes
    #if (A_LOWLID > 0.01)
      #local Lc = -LS.y + A_LOWLID*0.42;
      intersection {
        sphere { 0, 1 scale LS Toon(BodyLit, BodyShd, InkC, 0.09, 0, 0) }
        plane { y, Lc FlatTex(InkC) }
      }
    #end
    translate EC
  }
  // brow, projected onto the body surface
  #local BP = EC + <s*0.01, 0.27 + BrowH*0.075, 0>;
  #local BP = BC + (BR + 0.02)*vnormalize(BP - BC);
  sphere { 0, 1 scale <0.105, 0.03, 0.03> rotate z*(s*BrowT*22) translate BP
    Toon(Lin(<0.36, 0.14, 0.08>), Lin(<0.22, 0.08, 0.07>), InkC, 0.2, 0, 0) }
#end

#macro Arm(s, Raise, Fwd)
  #local Sh = BC + BR*0.9*vnormalize(<s*0.95, -0.22, -0.06>);
  #local Dr = vrotate(<0, -1, 0>, <Fwd, 0, s*Raise>);
  #local Hd = Sh + Dr*0.40;
  union {
    sphere_sweep { linear_spline 2, Sh, 0.072, Hd, 0.058 }
    sphere { Hd, 0.088 }
    Toon(BodyLit, BodyShd, InkC, 0.10, 1, 0)
  }
#end
#macro HandPos(s, Raise, Fwd)
  (BC + BR*0.9*vnormalize(<s*0.95, -0.22, -0.06>) + vrotate(<0, -1, 0>, <Fwd, 0, s*Raise>)*0.40)
#end

// the held seed sits on top of the right hand (Bloop carries it in one hand)
#macro SeedLocal()
  (HandPos(1, A_ARMRR, A_ARMRF) + y*0.035)
#end

#macro Bloop()
  union {
    sphere { BC, BR Toon(BodyLit, BodyShd, InkC, 0.028, 1, 0) }

    // feet (with taps)
    #for (s, -1, 1, 2)
      #local Lift = (s < 0 ? A_FOOTL : A_FOOTR);
      sphere { 0, 1 scale <0.19, 0.10, 0.26> rotate x*(-25*Lift) translate <s*0.26, 0.08 + 0.17*Lift, -0.12>
        Toon(FootLit, FootShd, InkC, 0.08, 1, 0) }
    #end

    Eye(-1, LidL, A_BROWLH, A_BROWLT)
    Eye( 1, LidR, A_BROWRH, A_BROWRT)

    // cheeks
    #if (PASS = 0)
      #for (s, -1, 1, 2)
        #local D = vnormalize(<0.62*s, -0.06, -0.78>);
        #local CK = Lin(<1.0, 0.45, 0.50>);
        sphere { 0, 1 scale <0.10, 0.06, 0.02>*(0.6 + 0.4*A_BLUSH)
          Reorient_Trans(<0, 0, -1>, D) translate BC + 0.615*D
          texture { pigment { rgbt <CK.x, CK.y, CK.z, 1 - 0.75*A_BLUSH> } finish { ambient 0 diffuse 0 emission 1 } }
          no_shadow }
      #end
    #end

    // mouth: a smile curve, or an open shape
    #local MD = vnormalize(<0, -0.16, -1>);
    #local MC = BC + BR*MD;
    #if (A_MOPEN < 0.04)
      sphere_sweep {
        cubic_spline 7,
        #for (i, -3, 3)
          #local uu = i/2.0;
          #local Q = MC + <uu*0.12*A_MW, A_MSMILE*0.055*(uu*uu) - A_MSMILE*0.025, 0>;
          BC + (BR + 0.006)*vnormalize(Q - BC), 0.019
          #if (i < 3) , #end
        #end
        FlatTex(InkC)
      }
    #else
      #local MW2 = 0.13*A_MW*(1 - 0.45*A_MO);
      #local MH  = 0.03 + 0.13*A_MOPEN;
      union {
        #if (A_MO > 0.5)
          sphere { 0, 1 scale <MW2, MH*0.85, 0.08> }
        #else
          intersection {
            sphere { 0, 1 scale <MW2, MH, 0.08> }
            plane { y, 0.012 }
          }
        #end
        Toon(Lin(<0.42, 0.08, 0.12>), Lin(<0.30, 0.04, 0.10>), InkC, 0.14, 0, 0)
        translate BC + (BR - 0.055)*MD + y*(A_MO > 0.5 ? 0 : 0.03)
      }
      sphere { 0, 1 scale <MW2*0.55, MH*0.35, 0.05> translate BC + (BR - 0.025)*MD - y*MH*0.45
        Toon(Lin(<1.0, 0.48, 0.52>), Lin(<0.70, 0.25, 0.35>), InkC, 0.2, 0, 0) }
    #end

    Arm(-1, A_ARMLR, A_ARMLF)
    Arm( 1, A_ARMRR, A_ARMRF)

    // springy antenna (spring offsets come from anim.py)
    #local AB = BC + <0, BR - 0.03, 0>;
    #local Droop = min(0, A_PERK);
    #local AT = AB + <A_ANTX, 0.44*(1 + 0.12*max(0, A_PERK)) + A_ANTY + Droop*0.2, A_ANTZ - Droop*0.22>;
    #local AM = AB + (AT - AB)*0.5 + <A_ANTX*0.25, 0.02, A_ANTZ*0.25 - Droop*0.06>;
    sphere_sweep {
      cubic_spline 5,
      AB - y*0.12, 0.028, AB, 0.028, AM, 0.026, AT, 0.024, AT + (AT - AM)*0.6, 0.024
      Toon(FootLit, FootShd, InkC, 0.3, 1, 0)
    }
    #local TipL = Mix(Lin(<1.0, 0.86, 0.25>), <2.4, 2.0, 0.8>, A_TIPGLOW);
    sphere { AT, 0.088 Toon(TipL, Lin(<0.95, 0.55, 0.20>), InkC, 0.10, 1, 1) }

    // emanata: surprise lines around the head
    #if (A_EMANATA > 0.02)
      #for (k, 0, 3)
        #local Ang = radians(38 + k*35 + (k > 1 ? 34 : 0));
        #local Dv = <cos(Ang), sin(Ang), 0>;
        sphere_sweep { linear_spline 2, BC + Dv*(BR*1.32), 0.022, BC + Dv*(BR*1.32 + 0.2*A_EMANATA), 0.022
          FlatTex(InkC) no_shadow }
      #end
    #end

    // seed carried in the right hand
    #if (A_SEED > 0.5 & A_SEED < 1.5)
      object { SeedObj() scale 1.3 translate SeedLocal() }
    #end

    scale <SXZ*(1 + 0.85*A_SMEAR), SY*(1 - 0.18*A_SMEAR), SXZ>
    rotate x*-A_LEANF
    rotate z*A_LEANS
    rotate y*A_YAW
    translate <A_BX, A_BY, A_BZ>
  }
#end

Bloop()

// a glint on the seed while Bloop holds it up (shot 3)
#if (A_SEED > 0.5 & A_SEED < 1.5 & A_GLINT > 0.01)
  #declare HM = SeedLocal() + y*0.26;
  #declare HMW = vrotate(vrotate(vrotate(<HM.x*SXZ, HM.y*SY, HM.z*SXZ>, x*-A_LEANF), z*A_LEANS), y*A_YAW) + <A_BX, A_BY, A_BZ>;
  Glint(HMW, A_GLINT*0.7)
#end
