# TITLE: Chaos game
# ABOUT: Random jumps that draw order. Triangle: jump halfway to a random corner, again and again, and the
# ABOUT: Sierpinski triangle appears. Fern: four simple rules picked at random grow Barnsley's fern.
# ABOUT: It stops by itself (the triangle takes about a minute, the fern about three), or press a key on the calculator
# ABOUT: to stop early. Then ENTER.
ClrHome
Menu("CHAOS GAME","TRIANGLE",1,"FERN",2,"QUIT",Q)
Lbl 1
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
0->Xmin
94->Xmax
0->Ymin
62->Ymax
{2,47,92}->L5
{1,61,1}->L6
47->X
30->Y
0->I
getKey
Repeat getKey or I>=1200
I+1->I
randInt(1,3)->R
(X+L5(R))/2->X
(Y+L6(R))/2->Y
Pt-On(X,Y)
End
Goto F
Lbl 2
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
-4.5->Xmin
4.5->Xmax
0->Ymin
10.2->Ymax
0->X
0->Y
0->I
getKey
Repeat getKey or I>=1000
I+1->I
rand->R
If R<.01
Then
0->U
.16Y->V
Else
If R<.86
Then
.85X+.04Y->U
-.04X+.85Y+1.6->V
Else
If R<.93
Then
.2X-.26Y->U
.23X+.22Y+1.6->V
Else
-.15X+.28Y->U
.26X+.24Y+.44->V
End
End
End
U->X
V->Y
Pt-On(X,Y)
End
Lbl F
Text(0,0,"ENTER TO FINISH")
Pause
ClrDraw
RecallGDB GDB0
Lbl Q
ClrHome
