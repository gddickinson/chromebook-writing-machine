# TITLE: Two dice
# ABOUT: Rolls two dice many times (up to 999) and draws how often each total comes up. With more rolls the
# ABOUT: bars settle into the triangle the maths predicts: 7 is the most likely total (1 in 6).
ClrHome
Disp "TWO DICE"
Input "HOW MANY ROLLS? ",N
max(1,min(999,iPart(N)))->N
Disp "ROLLING..."
randInt(1,6,N)+randInt(1,6,N)->L6
seq(sum(L6=K),K,2,12)->L5
max(L5)->M
StoreGDB GDB0
FnOff
PlotsOff
AxesOff
ClrDraw
0->Xmin
94->Xmax
0->Ymin
62->Ymax
For(K,2,12)
8+round(44L5(K-1)/M,0)->H
For(J,0,5)
Line(8K-14+J,8,8K-14+J,H)
End
End
Text(0,0,"ROLLS ",N)
Text(57,2,"2      7      12")
Pause
ClrDraw
RecallGDB GDB0
ClrHome
Disp "SEVENS",L5(6),"EXPECTED",round(N/6,1)
