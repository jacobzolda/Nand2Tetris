// Author: Jacob Zolda
// Date: July 24, 2025
// Description: left shift
// input: RAM[16]=A, RAM[17]=s
// output: RAM[18]=C

// lshift.asm
    @16
    D=M
    @18
    M=D     // result = A

    @17
    D=M
    @0
    M=D    // loop counter = s

// loop
(LOOP)
    @0
    D=M
    @END
    D;JLE   // end if loop counter <= 0

    // result = double result
    @18
    D=M
    M=D+M

    // decrement counter
    @0
    M=M-1
    @LOOP
    0;JMP   // jump back

// end loop
(END)
    @END
    0;JMP


