# TITLE: Quadratic solver
# ABOUT: Solves AX^2+BX+C=0. Gives the two roots (or one), the discriminant and the vertex; if the roots are
# ABOUT: complex it gives their real part and the plus-or-minus imaginary part.
ClrHome
Disp "AX^2+BX+C=0"
Prompt A,B,C
If A=0
Then
If B=0
Then
Disp "NO X TO FIND"
Stop
End
Disp "ONE ROOT X=",-C/B
Stop
End
B^2-4AC->D
Disp "DISCRIMINANT",D
If D>=0
Then
Disp "X=",(-B+sqrt(D))/(2A),(-B-sqrt(D))/(2A)
Else
Disp "COMPLEX: REAL",-B/(2A),"+/- IMAGINARY",sqrt(-D)/abs(2A)
End
Pause
Disp "VERTEX AT X=",-B/(2A),"Y=",C-B^2/(4A)
