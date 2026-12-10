# TITLE: Roman numerals
# ABOUT: Turns a number from 1 to 3999 into Roman numerals, e.g. 2026 = MMXXVI.
ClrHome
Disp "ROMAN NUMERALS"
Input "NUMBER 1-3999? ",N
iPart(N)->N
If N<1 or N>3999
Then
Disp "1 TO 3999 ONLY"
Stop
End
{1000,900,500,400,100,90,50,40,10,9,5,4,1}->L6
"M CMD CDC XCL XLX IXV IVI "->Str2
" "->Str1
For(I,1,13)
While N>=L6(I)
Str1+sub(Str2,2I-1,1)->Str1
If sub(Str2,2I,1)!=" "
Str1+sub(Str2,2I,1)->Str1
N-L6(I)->N
End
End
Disp Str1
