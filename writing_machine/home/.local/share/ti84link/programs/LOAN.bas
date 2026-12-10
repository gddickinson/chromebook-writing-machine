# TITLE: Loan payments
# ABOUT: Monthly payment for a loan or mortgage: the amount, the yearly interest rate in percent and the
# ABOUT: number of years. Also the total paid and how much of it is interest.
ClrHome
Disp "LOAN PAYMENTS"
Input "AMOUNT? ",P
Input "RATE % A YEAR? ",R
Input "YEARS? ",Y
R/1200->I
12Y->N
If I=0
Then
P/N->M
Else
P*I/(1-(1+I)^(-N))->M
End
Disp "EACH MONTH",round(M,2),"TOTAL PAID",round(M*N,2),"INTEREST",round(M*N-P,2)
