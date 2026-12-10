# TITLE: Guess my number
# ABOUT: The calculator thinks of a number from 1 to 100 and says higher or lower. Halving the range each time
# ABOUT: (a binary search) always wins in 7 guesses or fewer.
ClrHome
Disp "GUESS MY NUMBER","1 TO 100"
randInt(1,100)->N
0->T
Repeat G=N
Input "GUESS? ",G
T+1->T
If G<N
Disp "HIGHER"
If G>N
Disp "LOWER"
End
Disp "GOT IT! GUESSES",T
If T<=7
Disp "BINARY SEARCH!"
