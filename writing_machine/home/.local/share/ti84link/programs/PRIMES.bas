# TITLE: Prime factors
# ABOUT: Breaks a whole number into its prime factors, e.g. 360 = 2 2 2 3 3 5, and says when a number is prime.
# ABOUT: Big numbers (over a million or so) take a while: it tries each divisor in turn.
ClrHome
Disp "PRIME FACTORS"
Input "NUMBER? ",N
iPart(abs(N))->N
If N<2
Then
Disp "USE 2 OR MORE"
Stop
End
0->dim(L6)
N->M
2->F
While F*F<=M
While fPart(M/F)=0
F->L6(dim(L6)+1)
M/F->M
End
F+1+(F>2)->F
End
If M>1
M->L6(dim(L6)+1)
If dim(L6)=1
Then
Disp "IT'S PRIME!"
Else
Disp "FACTORS:"
Pause L6
End
