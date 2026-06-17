// Author: Jacob Zolda
// Date: July 24, 2025
// Description: signed multiplication C = A * B
// input: RAM[16]=A, RAM[17]=B
// output: RAM[18]=C

// smult.asm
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

    // check sign of B, retrieve absolute value
    @17
    D=M
    @B_CHECK
    D;JGE   // if B is positive, jump
    // B is negative
    @2
    D=M
    @FLIP_SIGN
    D;JEQ   // jump if sign is already 0
    // sign was 1 -> 0
    @2
    M=0     // flip sign
    @NEGATE_B
    0;JMP   // jump

(FLIP_SIGN)
    // flip sign to 1
    @2
    M=1 // product must be negative
(NEGATE_B)
    @17
    D=M
    D=-D    // D = -B
    @17
    M=D
(B_CHECK)

    // unsigned multiplication
    @17     // load B
    D=M
    @0      // loop counter
    M=D     // loop counter = B
    @18     
    M=0     // set result to 0

// loop
(LOOP)
    // check if counter > 0
    @0
    D=M
    @SIGN
    D;JLE   // end if loop counter <= 0

    // C = C + A
    @18
    D=M     // D = C
    @16
    D=D+M   // D = C + A
    @18
    M=D     // C = C + A

    // decrement counter
    @0
    M=M-1   // counter - 1
    @LOOP
    0;JMP   // jump back

(SIGN)
    // apply sign of product
    @2
    D=M
    @END
    D;JEQ   // if sign = 0, jump

    // sign = 1
    @18
    D=M
    D=-D
    @18
    M=D

// end loop
(END)
    @END
    0;JMP



