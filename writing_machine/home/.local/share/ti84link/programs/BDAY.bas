# TITLE: Birthday puzzle
# ABOUT: How likely is it that two people in a room share a birthday? Works out the chance exactly, then
# ABOUT: tries 20 imaginary rooms of random birthdays to see it happen. 23 people is already over 50%.
ClrHome
Disp "BIRTHDAY PUZZLE"
Input "PEOPLE? ",N
iPart(N)->N
If N<2
Then
Disp "NEED 2 OR MORE"
Stop
End
1->P
For(I,0,min(N,366)-1)
P*(365-I)/365->P
End
Disp "CHANCE TWO SHARE",round(100(1-P),2),"PERCENT"
Pause
If N>999
Stop
Disp "TRYING 20 ROOMS"
0->H
For(T,1,20)
randInt(1,365,N)->L6
SortA(L6)
H+(min(DeltaList(L6))=0)->H
End
Disp "ROOMS WITH PAIR",H
