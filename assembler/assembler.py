# -*- coding: utf-8 -*-
"""Assembler for the Hack processor.

Author: Naga Kandasamy
Date modified: August 5, 2025

Student name(s): Jacob Zolda
Date modified: 14AUG25
"""

import os
import sys
import re

"""The comp field is a c1 c2 c3 c4 c5 c6"""
valid_comp_patterns = {'0':'0101010', 
                       '1':'0111111',
                       '-1':'0111010',
                       'D':'0001100',
                       'A':'0110000',
                       '!D':'0001101',
                       '!A':'0110001',
                       '-D':'0001111',
                       '-A':'0110011',
                       'D+1':'0011111',
                       'A+1':'0110111',
                       'D-1':'0001110',
                       'A-1':'0110010',
                       'D+A':'0000010',
                       'D-A':'0010011',
                       'A-D':'0000111',
                       'D&A':'0000000',
                       'D|A':'0010101',
                       'M':'1110000',
                       '!M':'1110001',
                       '-M':'1110011',
                       'M+1':'1110111',
                       'M-1':'1110010',
                       'D+M':'1000010',
                       'M+D':'1000010',
                       'D-M':'1010011',
                       'M-D':'1000111',
                       'D&M':'1000000',
                       'D|M':'1010101'
                       }

"""The dest bits are d1 d2 d3"""
valid_dest_patterns = {'null':'000',
                       'M':'001',
                       'D':'010',
                       'MD':'011',
                       'A':'100',
                       'AM':'101',
                       'AD':'110',
                       'AMD':'111'
                       }

"""The jump fields are j1 j2 j3"""
valid_jmp_patterns =  {'null':'000',
                       'JGT':'001',
                       'JEQ':'010',
                       'JGE':'011',
                       'JLT':'100',
                       'JNE':'101',
                       'JLE':'110',
                       'JMP':'111'
                       }

"""Symbol table populated with predefined symbols and RAM locations"""
symbol_table = {'SP':0,
                'LCL':1,
                'ARG':2,
                'THIS':3,
                'THAT':4,
                'R0':0,
                'R1':1,
                'R2':2,
                'R3':3,
                'R4':4,
                'R5':5,
                'R6':6,
                'R7':7,
                'R8':8,
                'R9':9,
                'R10':10,
                'R11':11,
                'R12':12,
                'R13':13,
                'R14':14,
                'R15':15,
                'SCREEN':16384,
                'KBD':24576
                }

# global variables for passes
ir = []                 #IR list of parse instructions
NEXT_VAR_ADDRESS = 16   # first RAM address for user variables

_SYMBOL_RE = re.compile(r'^[A-Za-z_\.\$:][A-Za-z0-9_\.\$:]*$')

# functions
def is_valid_symbol(name: str) -> bool:
    return bool(_SYMBOL_RE.match(name))

def clean_line(line: str) -> str:
    # remove // comments
    i = line.find('//')
    if i != -1:
        line = line[:i]
    # remove whitespace
    return ''.join(ch for ch in line if not ch.isspace())

def print_intermediate_representation(ir):
    """Print intermediate representation"""
    
    for i in ir:
        print()
        for key, value in i.items():
            print(key, ':', value)

        
def print_instruction_fields(s):
    """Print fields in instruction"""
    
    print()
    for key, value in s.items():
        print(key, ':', value)


def valid_tokens(s):
    """Return True if tokens belong to valid instruction-field patterns"""
    typeinst = s.get('instruction_type', '')
    if typeinst == 'A':
        valtype = s.get('value_type', '')
        val = s.get('value', '')
        if valtype == 'const':
            if not str(val).isdigit():
                return False
            n = int(val)
            return 0 <= n < (1<<15) # 15 bits
        elif valtype == 'symbol':
            return is_valid_symbol(val)
        else:
            return False
    elif typeinst == 'C':
        return (s.get('comp', '') in valid_comp_patterns and
                s.get('dest', 'null') in valid_dest_patterns and
                s.get('jmp', 'null') in valid_jmp_patterns)
    elif typeinst == 'L':
        return is_valid_symbol(s.get('value', '')) # label declaration
    return False


def parse(command):
    """Implements finite automate to scan hack assembly commands and parse them.

    WHITE SPACE: Space characters are ignored. Empty lines are ignored.
    
    COMMENT: Text beginning with two slashes (//) and ending at the end of the line is considered 
    comment and is ignored.
    
    CONSTANTS: Must be non-negative and are written in decimal notation. 
    
    SYMBOL: A user-defined symbol can be any sequence of letters, digits, underscore (_), dot (.), 
    dollar sign ($), and colon (:) that does not begin with a digit.
    
    LABEL: (SYMBOL)
    """
    
    # Data structure to hold the parsed fields for the command
    s = {}
    s['instruction_type'] = ''
    s['value'] = ''
    s['value_type'] = ''
    s['dest'] = ''
    s['comp'] = ''
    s['jmp'] = ''
    s['status'] = 0

    if not command:
        return s

    # label
    if command.startswith('(') and command.endswith(')'):
        label = command[1:-1]
        s['instruction_type'] = 'L'
        s['value'] = label
        s['value_type'] = 'label'
        s['status'] = 1 if valid_tokens(s) else 0
        return s
    
    # A-instruction @value
    if command.startswith('@'):
        token = command[1:]
        s['instruction_type'] = 'A'
        if token.isdigit():
            s['value_type'] = 'const'
            s['value'] = token
        else:
            s['value_type'] = 'symbol'
            s['value'] = token
        s['status'] = 1 if valid_tokens(s) else 0
        return s

    # Valid operands and operations for C-type instructions
    # valid_operands = '01DMA'
    # valid_operations = '+-&|'

    # C- instruction dest=comp;jmp
    dest = 'null'
    comp = command
    jmp = 'null'

    if '=' in command:
        dest, comp = command.split('=', 1)
    if ';' in comp:
        comp, jmp = comp.split(';', 1)

    s['instruction_type'] = 'C'
    s['dest'] = dest if dest else 'null'
    s['comp'] = comp
    s['jmp'] = jmp if jmp else 'null'
    s['status'] = 1 if valid_tokens(s) else 0    
    return s    
   
def generate_machine_code():
    """Generate machine code from intermediate data structure"""
    global ir, symbol_table    
    machine_code = []
    next_var = NEXT_VAR_ADDRESS

    for s in ir:
        if s['instruction_type'] == 'A':
            # find address
            if s['value_type'] == 'const':
                address = int(s['value'])
            else:
                symb = s['value']
                if symb not in symbol_table:
                    symbol_table[symb] = next_var # first time seeing var -> RAM
                    next_var += 1
                address = symbol_table[symb]
            if address < 0 or address >= (1 << 15):
                s['status'] = 0 # out of 15 bit range
                return []
            code = '0'+ format(address, '015b')
            machine_code.append(code)

        elif s['instruction_type'] == 'C':
            comp_bits = valid_comp_patterns[s['comp']]
            dest_bits = valid_dest_patterns[s['dest']]
            jmp_bits = valid_jmp_patterns[s['jmp']]
            code = '111' + comp_bits + dest_bits + jmp_bits
            machine_code.append(code)

    return machine_code
    

def print_machine_code(machine_code):
    """Print generated machine code"""
    
    rom_address = 0
    for code in machine_code:
        print(rom_address, ':', code)
        rom_address = rom_address + 1


def run_assembler(file_name):      
    """Pass 1: Parse the assembly commands into an intermediate data structure.
    This can be a list of elements, called ir, where each element is a dictionary with the following 
    structure: 
    
    s['instruction_type'] = ''
    s['value'] = ''
    s['value_type'] = ''
    s['dest'] = ''
    s['comp'] = ''
    s['jmp'] = ''
    s['status'] = 0
    
    The symbol table is also generated in this step.    
    """
    global ir, symbol_table
    ir = []

    rom_addr = 0
    line_num = 0
    
    # Pass 1 of the assembler to generate the intermediate data structures
    with open(file_name, 'r') as f:
        for raw in f:  
            line_num += 1
            command = clean_line(raw)
            if not command:
                continue

            # label handling so not in IR
            if command.startswith('(') and command.endswith(')'):
                label = command[1:-1]
                if not is_valid_symbol(label):
                    print(f"Syntax error on line {line_num}: invalid label '{label}'")
                    return []
                # attach label to ROM address
                symbol_table[label] = rom_addr
                continue

            # parse and put in IR
            s = parse(command)
            if not s['status']:
                print(f"Syntaxe error on line {line_num}: {raw.rstrip()}")
                return []
            if s['instruction_type'] in ('A', 'C'):
                ir.append(s)
                rom_addr += 1
    
    # Pass 2 of assembler to generate the machine code from the intermediate data structures
    machine_code = generate_machine_code()
    
    return machine_code
    
  
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: Python assembler.py file-name.asm")
        print("Example: Python assembler.py series_sum.asm")
    else:
        print("Assembling file:", sys.argv[1])
        print()
        file_name_minus_extension, _ = os.path.splitext(sys.argv[1])
        output_file = file_name_minus_extension + '.hack'
        machine_code = run_assembler(sys.argv[1])
        if machine_code:
            print('Machine code was generated successfully');
            print('Writing machine code output to file:', output_file)
            f = open(output_file, 'w')
            for s in machine_code:
                f.write('%s\n' %s)
            f.close()
        else:
            print('Error generating machine code')
            
        

    
    
    
    
