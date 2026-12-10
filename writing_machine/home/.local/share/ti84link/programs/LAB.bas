# TITLE: Lab helper
# ABOUT: A menu of bench sums: C1V1=C2V2 (type 0 for the one you want), a serial dilution table, how much to
# ABOUT: weigh out for a solution (molarity, volume in mL, molecular weight), and half-life decay.
Lbl M
ClrHome
Menu("LAB HELPER","C1V1=C2V2",1,"SERIAL DILUTE",2,"MAKE SOLUTION",3,"HALF-LIFE",4,"QUIT",Q)
Lbl 1
ClrHome
Disp "TYPE 0 FOR THE","ONE TO FIND"
Input "C1? ",A
Input "V1? ",B
Input "C2? ",C
Input "V2? ",D
If (A=0)+(B=0)+(C=0)+(D=0)!=1
Then
Disp "EXACTLY ONE 0"
Pause
Goto M
End
If A=0
Then
C*D/B->A
Disp "C1=",A
End
If B=0
Then
C*D/A->B
Disp "V1=",B
End
If C=0
Then
A*B/D->C
Disp "C2=",C
End
If D=0
Then
A*B/C->D
Disp "V2=",D
End
Disp "ADD DILUENT",D-B
Pause
Goto M
Lbl 2
ClrHome
Input "START CONC? ",C
Input "FOLD EACH TUBE? ",F
Input "TUBES? ",N
seq(C/F^I,I,1,N)->L6
Disp "TUBE 1 FIRST:"
Pause L6
Goto M
Lbl 3
ClrHome
Input "MOLAR (M)? ",M
Input "VOLUME (ML)? ",V
Input "MOL WT (G/MOL)? ",W
Disp "WEIGH OUT (G)",M*V/1000*W,"MILLIGRAMS",M*V*W
Pause
Goto M
Lbl 4
ClrHome
Input "HALF-LIFE? ",H
Input "START AMOUNT? ",A
Input "TIME PASSED? ",T
Disp "AMOUNT LEFT",A*.5^(T/H),"PERCENT LEFT",100*.5^(T/H)
Pause
Goto M
Lbl Q
ClrHome
