# nand2tetris: Gates to a Working Computer

A from-scratch computer built in the style of the [nand2tetris](https://www.nand2tetris.org/) ("The Elements of Computing Systems") course project, completed for ECE-350 (Computer Architecture) at Drexel University. Each stage is built on top of the last, starting from logic gates and ending with a working toolchain that runs programs on the computer:

1. **`gates/`** — Hardware Description Language (HDL) implementations of an adder (ripple-carry, carry-select, carry-lookahead), a 16-bit ALU, RAM (8/64-register hierarchy built from a single bit register), and a program counter.
2. **`computer/`** — The full Hack `CPU.hdl` and `Computer.hdl`, combining the ALU, registers, and memory into a complete CPU and computer, verified against `.tst` test scripts and sample `.hack` programs (`Add`, `Max`, `Rect`, `mult`, `seriesSum`).
3. **`assembler/`** — A two-pass Python assembler that translates Hack assembly (`.asm`) into Hack machine code (`.hack`): resolves labels in pass one, then encodes A-/C-instructions and auto-allocates variables in pass two.
4. **`vm_translator/`** — Two iterations of a VM-to-assembly translator (the back end of a simple stack-based virtual machine, in the spirit of the JVM): `v1` translates a single `.vm` file, `v2` translates an entire program directory (with `Sys.init`, multiple files, function calls, and the standard test programs — `fibonacci`, `factorial`, `add`, etc.) into one assembled program.
5. **`assembly_programs/`** — Hand-written Hack assembly programs: signed/unsigned multiplication and division, and logical shift.

Every stage was verified against the official nand2tetris hardware/CPU simulator and test scripts; the `.tst`/`.cmp` files in `gates/` and `computer/` are the test scripts used to do that.

## Tech

HDL (custom Hack hardware description language) · Python (assembler, VM translator)

## Running the toolchain

```sh
cd assembler && python assembler.py Add.asm        # -> Add.hack
cd vm_translator/v1 && python vm_translator.py assignment.vm   # -> assignment.asm
cd vm_translator/v2 && python vm_translator_v2.py out.asm ./fibonacci  # -> fibonacci/out.asm
```

The `.hdl` files require the nand2tetris hardware simulator (free, from the link above) to load and test interactively; the `.tst` scripts included alongside each chip are the ones used to verify it.

---
*Completed as coursework for ECE-350 at Drexel University; shared for portfolio purposes. Assignment specs, the course's HDL guide, and quiz materials have been removed — this contains only my own implementation. See nand2tetris.org for the original course materials and project specs.*
