# TITLE: Pi from random darts
# ABOUT: Throws random darts at a square with a quarter circle in it. The share that land inside is about
# ABOUT: pi/4, so 4 x (inside / thrown) estimates pi. Watch the dots and the running estimate; 500 darts take
# ABOUT: about a minute. Shows how slowly random estimates settle.
ClrHome
Disp "PI FROM DARTS"
Input "HOW MANY? ",N
max(1,iPart(N))->N
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
For(I,0,62)
Pxl-On(62-int(sqrt(3844-I^2)),I)
End
0->H
Text(8,66,"PI  IS")
Text(15,66,"ABOUT")
For(I,1,N)
rand->X
rand->Y
H+(X^2+Y^2<=1)->H
Pxl-On(62-int(62Y),int(62X))
If fPart(I/25)=0
Text(24,66,round(4H/I,3),"        ")
End
Text(24,66,round(4H/N,3),"        ")
Pause
ClrDraw
RecallGDB GDB0
ClrHome
Disp "DARTS",N,"PI IS ABOUT",4H/N,"OFF BY",4H/N-pi
