// Author: Jacob Zolda
// Date: July 24, 2025
// Description: unsigned multiplication C = A * B (A, B >= 0)
// input: RAM[16]=A, RAM[17]=B
// output: RAM[18]=C
// RAM[0] as loop counter for repeated addition

// mult.asm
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
    @END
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

// end loop
(END)
    @END
    0;JMP



