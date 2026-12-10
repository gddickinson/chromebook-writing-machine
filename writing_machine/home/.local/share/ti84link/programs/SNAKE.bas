# TITLE: Snake
# ABOUT: The classic game on the home screen: arrow keys steer, eat the stars, don't bite yourself.
# ABOUT: Press MODE to stop. (From the TI-84-plus project on the MacBook.)
ClrHome
99->dim(L1)
Fill(0,L1)
4->Y
8->X
26->K
0->S
3->N
0->H
0->Z
2->A
12->B
Output(A,B,"*")
Repeat Z
getKey->G
If G=45
1->Z
If (G=24 and K!=26) or (G=26 and K!=24) or (G=25 and K!=34) or (G=34 and K!=25)
G->K
X+(K=26)-(K=24)->X
Y+(K=34)-(K=25)->Y
X+16(X<1)-16(X>16)->X
Y+8(Y<1)-8(Y>8)->Y
20Y+X->P
H+1-99(H=99)->H
H-N->T
T+99(T<1)->T
L1(T)->Q
If Q
Then
Output(int(Q/20),20fPart(Q/20)," ")
0->L1(T)
End
If sum(L1=P)
1->Z
P->L1(H)
Output(Y,X,"O")
If X=B and Y=A
Then
S+1->S
N+(N<97)->N
Repeat not(sum(L1=20A+B))
randInt(1,8)->A
randInt(1,16)->B
End
Output(A,B,"*")
End
End
ClrList L1
ClrHome
Output(4,4,"GAME OVER")
Output(5,4,"SCORE")
Output(5,10,S)
Pause
ClrHome
