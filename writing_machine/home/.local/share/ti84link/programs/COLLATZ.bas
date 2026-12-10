# TITLE: Collatz 3N+1
# ABOUT: Halve if even, 3N+1 if odd; every start tried so far reaches 1. Shows the steps and the highest point,
# ABOUT: then draws the path. Try 27 (111 steps, up to 9232). Starts up to about 1e9; long paths stop at 998 steps.
ClrHome
Disp "COLLATZ 3N+1"
Input "START? ",N
max(1,iPart(abs(N)))->N
N->M
0->K
{N}->L5
While N>1 and K<998
If fPart(N/2)=0
Then
N/2->N
Else
3N+1->N
End
K+1->K
N->L5(K+1)
max(M,N)->M
End
Disp "STEPS",K,"HIGHEST",M
Pause
If K<2
Stop
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
0->Xmin
K->Xmax
0->Ymin
M*1.1->Ymax
For(I,1,K)
Line(I-1,L5(I),I,L5(I+1))
End
Text(0,0,"STEPS ",K)
Pause
ClrDraw
RecallGDB GDB0
ClrHome
