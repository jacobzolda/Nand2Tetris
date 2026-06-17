// Author: Jacob Zolda
// Date: July 24, 2025
// Description: unsigned divsion Q = A / B (A >= 0, B > 0)
// input: RAM[16]=A (dividend), RAM[17]=B (divisor)
// output: RAM[18]=Q (quotient), RAM[19]=R (remainder)

// divide.asm
    @18
    M=0     // Q = 0
    @16
    D=M
    @19
    M=D     // R = A

// loop
(LOOP)
    // if remainder - divisor < 0 -> END
    @19
    D=M     // D = R
    @17
    D=D-M   // D = R - B
    @END
    D;JLT

    // remainder = remainder - divisor
    @17
    D=M     // D = B
    @19
    M=M-D   // R = R - B

    // increment quotient
    @18
    M=M+1   // Q = Q + 1
    @LOOP
    0;JMP   // jump back

// end loop
(END)
    @END
    0;JMP
