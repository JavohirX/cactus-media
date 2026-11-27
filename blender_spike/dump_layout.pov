// Replays the seeded set-dressing loops of not_yet/film.pov and writes the exact parameters to layout.csv,
// so the Blender scene has the identical layout (POV-Ray's rand() cannot be reproduced in Python).
// The rand() call ORDER below must stay identical to film.pov lines 245-376.
// run: cd not_yet && povray +I../blender_spike/dump_layout.pov +W2 +H2 -D -V +O../blender_spike/_dump.png +L<include dir>
#version 3.8;
global_settings { assumed_gamma 1.0 }
camera { location <0, 1, -5> look_at <0, 0, 0> }
#fopen F "../blender_spike/layout.csv" write

#declare fPathD = function(x, z) {
  abs(z - (0.35 + 0.17*(x + 0.8) + 0.25*sin(0.5*x))) + max(0, x - 0.9)*2.5
}
#macro W(V) str(V, 0, 6) #end

// ---- trees: TREE,id,Px,Pz,H,Sz,Sd then LEAF,id,x,y,z,r (relative to the tree base)
#declare TreeId = 0;
#macro Tree(P, H, Sz, Sd)
  #write(F, "TREE,", TreeId, ",", W(P.x), ",", W(P.z), ",", W(H), ",", W(Sz), ",", W(Sd), "\n")
  #local RS = seed(Sd);
  #for (k, 0, 7)
    #local A  = k*47 + rand(RS)*30;
    #local RR = (0.55 + 0.45*rand(RS))*Sz;
    #local CP = <cos(radians(A))*0.75*Sz*rand(RS), H + 0.35*Sz + rand(RS)*1.0*Sz, sin(radians(A))*0.75*Sz*rand(RS)>;
    #write(F, "LEAF,", TreeId, ",", W(CP.x), ",", W(CP.y), ",", W(CP.z), ",", W(RR), "\n")
  #end
  #declare TreeId = TreeId + 1;
#end
Tree(< -7.6, 0,  6.0>, 2.3, 1.55, 11)
Tree(<-11.5, 0,  2.2>, 2.0, 1.35, 12)
Tree(<  4.8, 0,  7.6>, 2.5, 1.70, 13)
Tree(<  8.6, 0,  3.2>, 1.9, 1.30, 14)
Tree(< 13.0, 0, 11.0>, 2.6, 1.80, 16)
Tree(< -4.0, 0, 12.5>, 2.4, 1.50, 15)
Tree(< -18., 0,  9.0>, 2.6, 1.90, 17)
Tree(< 18.0, 0,  4.0>, 2.2, 1.60, 18)
// shots 9 and 10 (film.pov line 262): two other trees instead of three (ids 8, 9)
Tree(<  2.6, 0,  9.5>, 2.3, 1.45, 13)
Tree(< 16.5, 0,  3.5>, 1.9, 1.30, 14)

// ---- bushes: BUSH,id,Px,Pz,Sz then BSPH,id,x,y,z,r
#declare BushId = 0;
#macro Bush(P, Sz, Sd)
  #write(F, "BUSH,", BushId, ",", W(P.x), ",", W(P.z), ",", W(Sz), "\n")
  #local RS = seed(Sd);
  #for (k, 0, 3)
    #local C = <(rand(RS) - 0.5)*1.2*Sz, 0.25*Sz + rand(RS)*0.2*Sz, (rand(RS) - 0.5)*0.8*Sz>;
    #local R = (0.35 + 0.25*rand(RS))*Sz;
    #write(F, "BSPH,", BushId, ",", W(C.x), ",", W(C.y), ",", W(C.z), ",", W(R), "\n")
  #end
  #declare BushId = BushId + 1;
#end
Bush(<-5.6, 0, 4.2>, 1.0, 21)
Bush(<-9.4, 0, 4.6>, 1.2, 22)
Bush(< 3.4, 0, 5.4>, 1.1, 23)
Bush(< 6.6, 0, 5.8>, 0.9, 24)
Bush(<-2.4, 0, 6.8>, 0.8, 25)
Bush(<-13., 0, 0.8>, 1.1, 26)

// ---- tufts: TUFT,X,Z,S,Ry,Ph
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
    #write(F, "TUFT,", W(X), ",", W(Z), ",", W(S), ",", W(Ry), ",", W(Ph), "\n")
  #end
#end
// shot C has A_SHOT = 3 in not_yet (shots are numbered from 1): film.pov line 370 "hero tufts framing the close-up"
#write(F, "HTUFT,", W(2.25), ",", W(0.05), ",", W(1.5), ",", W(30), ",", W(0.3), "
")
#write(F, "HTUFT,", W(2.05), ",", W(-0.35), ",", W(1.2), ",", W(80), ",", W(1.3), "
")
#write(F, "TUFT,", W(-0.9), ",", W(1.4), ",", W(1.3), ",", W(10), ",", W(2.0), "\n")

// ---- flowers: FLOWER,X,Z,S,Ci,Ph
#declare RF = seed(99);
#for (i, 0, 110)
  #local X = -15 + 24*rand(RF);
  #local Z = -8 + 19*rand(RF);
  #local Ci = floor(rand(RF)*4);
  #local S = 0.9 + 0.5*rand(RF);
  #local Ph = rand(RF)*6.28;
  #if (fPathD(X, Z) > 0.5 & !(X > -1.4 & X < 2.5 & Z > -0.7 & Z < 1.8))
    #write(F, "FLOWER,", W(X), ",", W(Z), ",", W(S), ",", Ci, ",", W(Ph), "\n")
  #end
#end
#write(F, "HFLOWER,", W(2.35), ",", W(-0.25), ",", W(1.1), ",", 0, ",", W(0.5), "
")
#write(F, "FLOWER,", W(-0.4), ",", W(1.5), ",", W(1.0), ",", 3, ",", W(1.5), "\n")
#fclose F
sphere { 0, 0.1 pigment { rgb 1 } }
