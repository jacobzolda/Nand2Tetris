// Author: Jacob Zolda
// Date: July 24, 2025
// Description: signed divsion Q = A / B (B > 0)
// input: RAM[16]=A (dividend), RAM[17]=B (divisor)
// output: RAM[18]=Q (quotient), RAM[19]=R (remainder)

// sdivide.asm
    // create sign flag
    @2
    M=0     // assume result is positive

    // check sign of A, retrieve absolute value
    @16
    D=M
    @A_CHECK
    D;JGE   // if A is positive, jump
    // A is negative
    @2
    M=1     // change sign to negative
    D=-D    // D = -A
    @16
    M=D
(A_CHECK)

    // unsigned division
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
    @SIGN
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

(SIGN)
    // apply sign of product
    @2
    D=M
    @END
    D;JEQ   // if sign = 0, jump

    // sign = 1, check if remainder = 0
    @19
    D=M
    @REM
    D;JEQ   // jump if R = 0

    // R != 0
    @18
    D=M
    D=D+1
    D=-D
    @18
    M=D

    // subtract remainder from divisor
    @17
    D=M
    @19
    D=D-M
    M=D     // new remainder
    @END
    0;JMP

(REM)
    // R = 0
    @18
    D=M
    D=-D
    @18
    M=D

// end loop
(END)
    @END
    0;JMP
