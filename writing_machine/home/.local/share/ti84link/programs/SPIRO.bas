# TITLE: Spirograph
# ABOUT: Draws the curve traced by a pen in a small wheel (radius r) rolling inside a big ring (radius R), like a
# ABOUT: spirograph. Try R=5 r=3 d=5, or R=7 r=4 d=6, or R=10 r=7 d=3. Whole numbers close the pattern.
# ABOUT: Switches the calculator to radians.
ClrHome
Disp "SPIROGRAPH"
Input "RING R? ",A
Input "WHEEL R? ",B
Input "PEN FROM CENTRE? ",D
If B=0 or B=A
Then
Disp "WHEEL MUST DIFFER"
Stop
End
Radian
abs(A-B)+abs(D)->E
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
-E*1.1->Ymin
E*1.1->Ymax
-E*1.65->Xmin
E*1.65->Xmax
2pi*B/gcd(round(A,0),round(B,0))->Z
A-B+D->P
0->Q
For(T,0,Z,pi/24)
(A-B)cos(T)+Dcos((A-B)T/B)->X
(A-B)sin(T)-Dsin((A-B)T/B)->Y
Line(P,Q,X,Y)
X->P
Y->Q
End
Pause
ClrDraw
RecallGDB GDB0
ClrHome
