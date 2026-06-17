# -*- coding: utf-8 -*-
"""
Compiler backend targeting the Hack processor.
Translates from a stack-based intermediate representation language for the virtual machine to Hack assembly code.

Author: Naga Kandasamy
Date modified: August 14, 2025

Student name(s): Jacob Zolda 
Date modified: 28AUG25
"""
import os
import sys

STATIC_PREFIX = ""

def generate_exit_code():
    """Generate some epilogue code that places the program, upon completion, into 
    an infinite loop. 
    """
    s = []
    s.append('(ALL_DONE)')
    s.append('0;JMP')
    return s


def generate_push_code(segment, index):
    """Generate assembly code to push value into the stack.
    Variable is read from the specified memory segment using (base + index) addressing.
    """
    s = [] 
        
    if segment == 'constant':
        s += [
            '@' + str(index),
            'D=A',
            '@SP', 'A=M', 'M=D',
            '@SP', 'M=M+1'
        ] 
        return s
    
    # base+index → R13, then D = *addr
    def load_segment_value_at(base):
        return [
            '@' + str(index), 'D=A',
            '@' + base,       'D=D+M',
            '@R13', 'M=D',
            '@R13', 'A=M', 'D=M'
        ]

    # local/argument/this/that
    base_map = {'local':'LCL','argument':'ARG','this':'THIS','that':'THAT'}
    if segment in base_map:
        s += load_segment_value_at(base_map[segment])
        s += ['@SP','A=M','M=D','@SP','M=M+1']
        return s

    # temp: base = 5
    if segment == 'temp':
        s += [
            '@' + str(index), 'D=A',
            '@5', 'D=D+A',
            '@R13', 'M=D',
            '@R13', 'A=M', 'D=M',
            '@SP','A=M','M=D',
            '@SP','M=M+1'
        ]
        return s

    # pointer: 0->THIS (3), 1->THAT (4)
    if segment == 'pointer':
        if str(index) == '0':
            s += ['@THIS','D=M']
        elif str(index) == '1':
            s += ['@THAT','D=M']
        else:
            return []
        s += ['@SP','A=M','M=D','@SP','M=M+1']
        return s

    # static: use symbol <file>.<index>
    if segment == 'static':
        symbol = f'{STATIC_PREFIX}.{index}'
        s += ['@' + symbol, 'D=M', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']
        return s
    
    return s
    

def generate_pop_code(segment, index):
    """Generate assembly code to pop value from the stack.
    The popped value is stored in the specified memory segment using (base + index) 
    addressing.
    """
    s = []
    
    # compute target address into R13 if needed
    def addr_to_R13_for_base(base):
        return [
            '@' + str(index), 'D=A',
            '@' + base,       'D=D+M',
            '@R13', 'M=D'
        ]

    # local/argument/this/that
    base_map = {'local':'LCL','argument':'ARG','this':'THIS','that':'THAT'}
    if segment in base_map:
        s += addr_to_R13_for_base(base_map[segment])
        s += [
            '@SP','M=M-1','A=M','D=M',   # D = pop()
            '@R13','A=M','M=D'
        ]
        return s

    # temp: base = 5
    if segment == 'temp':
        s += [
            '@' + str(index), 'D=A',
            '@5', 'D=D+A',
            '@R13', 'M=D',
            '@SP','M=M-1','A=M','D=M',
            '@R13','A=M','M=D'
        ]
        return s

    # pointer: 0->THIS, 1->THAT
    if segment == 'pointer':
        if str(index) == '0':
            dest = 'THIS'
        elif str(index) == '1':
            dest = 'THAT'
        else:
            return []
        s += ['@SP','M=M-1','A=M','D=M', '@'+dest, 'M=D']
        return s

    # static
    if segment == 'static':
        symbol = f'{STATIC_PREFIX}.{index}'
        s += ['@SP','M=M-1','A=M','D=M', '@'+symbol, 'M=D']
        return s
       
    return s


def generate_arithmetic_or_logic_code(operation):
    """Generate assembly code to perform the specified ALU operation. 
    The two operands are popped from the stack and the result of the operation 
    placed back in the stack.
    """
    s = []
    
    # y = pop(), x is at *(SP-1)
    s += ['@SP','M=M-1','A=M','D=M',   # D = y
          '@SP','A=M-1']               # A points to x

    if operation == 'add':
        s += ['M=D+M']
    elif operation == 'sub':
        s += ['M=D-M']     # x = x - y
    elif operation == 'and':
        s += ['M=D&M']
    elif operation == 'or':
        s += ['M=D|M']
    else:
        # mult/div do nothing
        pass
                 
    return s


def generate_unary_operation_code(operation):
    """Generate assembly code to perform the specified unary operation. 
    The operand is popped from the stack and the result of the operation 
    placed back in the stack.
    """
    s = []
    # *(SP-1)
    s += ['@SP', 'A=M-1']
    if operation == 'neg':
        s += ['M=-M']
    elif operation == 'not':
        s += ['M=!M']
    return s


def generate_relation_code(operation, line_number):
    """Generate assembly code to perform the specified relational operation. 
    The two operands are popped from the stack and the result of the operation 
    placed back in the stack.
    """
    s = []
    label_1 = ''
    label_2 = ''
    
    s.append('@SP')
    s.append('M=M-1')           # Adjust stack pointer
    s.append('A=M')
    s.append('D=M')             # D  = operand2
    s.append('@SP')
    s.append('M=M-1')           # Adjust stack pointer to get to operand #1
    s.append('A=M')
        
    if operation == 'lt':
        s.append('D=M-D')       # D = operand1 - operand2
        label_1 = 'IF_LT_' + str(line_number)
        s.append('@' + label_1)
        s.append('D;JLT')       # if operand1 < operand2 goto IF_LT_*
        s.append('@SP')
        s.append('A=M')
        s.append('M=0')          # Push result on stack 
        s.append('@SP')
        s.append('M=M+1')
        label_2 = 'END_IF_ELSE_' + str(line_number)
        s.append('@' + label_2)
        s.append('0;JMP')
        s.append('(' + label_1 + ')')
        s.append('@SP')
        s.append('A=M')
        s.append('M=-1')        # Push result on stack
        s.append('@SP')
        s.append('M=M+1')
        s.append('(' + label_2 + ')')
        
    elif operation == 'eq':
        s.append('D=M-D')       # D = operand1 - operand2
        label_1 = 'IF_EQ_' + str(line_number)
        s.append('@' + label_1)
        s.append('D;JEQ')       # if operand1 == operand2
        s.append('@SP')
        s.append('A=M')
        s.append('M=0')         # false
        s.append('@SP')
        s.append('M=M+1')
        label_2 = 'END_IF_ELSE_' + str(line_number)
        s.append('@' + label_2)
        s.append('0;JMP')
        s.append('(' + label_1 + ')')
        s.append('@SP')
        s.append('A=M')
        s.append('M=-1')        # true
        s.append('@SP')
        s.append('M=M+1')
        s.append('(' + label_2 + ')')

    elif operation == 'gt':
        s.append('D=M-D')       # D = operand1 - operand2
        label_1 = 'IF_GT_' + str(line_number)
        s.append('@' + label_1)
        s.append('D;JGT')       # if operand1 > operand2
        s.append('@SP')
        s.append('A=M')
        s.append('M=0')         # false
        s.append('@SP')
        s.append('M=M+1')
        label_2 = 'END_IF_ELSE_' + str(line_number)
        s.append('@' + label_2)
        s.append('0;JMP')
        s.append('(' + label_1 + ')')
        s.append('@SP')
        s.append('A=M')
        s.append('M=-1')        # true
        s.append('@SP')
        s.append('M=M+1')
        s.append('(' + label_2 + ')')
    
    return s
  
def generate_set_code(register, value):
    """Generate assembly code for set"""
    s = []
    
    s.append('@' + value)
    s.append('D=A')
    
    if register == 'sp':
        s.append('@SP')
    
    if register == 'local':
        s.append('@LCL')
    
    if register == 'argument':
        s.append('@ARG')
        
    if register == 'this':
        s.append('@THIS')
        
    if register == 'that':
        s.append('@THAT')
        
    s.append('M=D')
    
    return s


def translate(tokens, line_number):
    """Translate a VM command/statement into the corresponding Hack assembly commands/statements."""
    s = []
    
    if tokens[0] == 'push':
        s = generate_push_code(tokens[1], tokens[2])    # Generate code to push into stack
        
    elif tokens[0] == 'pop':
        s = generate_pop_code(tokens[1], tokens[2])     # Generate code to pop from stack
        
    elif tokens[0] == 'add' or tokens[0] == 'sub' \
         or tokens[0] == 'mult' or tokens[0] == 'div' \
         or tokens[0] == 'or' or tokens[0] == 'and':
        s = generate_arithmetic_or_logic_code(tokens[0])  # Generate code for ALU operation
        
    elif tokens[0] == 'neg' or tokens[0] == 'not':
        s = generate_unary_operation_code(tokens[0])    # Generate code for unary operations
        
    elif tokens[0] == 'eq' or tokens[0] == 'lt' or tokens[0] == 'gt':
        s = generate_relation_code(tokens[0], line_number)
      
    elif tokens[0] == 'set':
        s = generate_set_code(tokens[1], tokens[2])
    
    elif tokens[0] == 'end':
        s = generate_exit_code()
        
    else:
        print('translate: Unknown operation')           # Unknown operation 
    
    return s

def run_vm_translator(file_name):
    """Main translator code. """
    assembly_code = []
    line_number = 1
    
    with open(file_name, 'r') as f:
        for command in f:        
            # print("Translating line:", line_number, command)
            tokens = (command.rstrip('\n')).split()
            
            # Ignore blank lines
            if not tokens:
                continue            
            
            if tokens[0] == '//':
                continue                                # Ignore comment       
            else:
                s = translate(tokens, line_number)
                line_number = line_number + 1
            
            if s:
                for i in s:
                    assembly_code.append(i)
            else:
                assembly_code = []
                return assembly_code
    
    return assembly_code


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: Python vm_translator.py file-name.vm")
        print("Example: Python vm_translator.py some-program.vm")
    else:
        print("Translating VM file:", sys.argv[1])
        print()
        file_name_minus_extension, _ = os.path.splitext(sys.argv[1])
        STATIC_PREFIX = os.path.basename(file_name_minus_extension)
        output_file = file_name_minus_extension + '.asm'
        assembly_code = run_vm_translator(sys.argv[1])
        if assembly_code:
            print('Assembly code generated successfully');
            print('Writing output to file:', output_file)
            f = open(output_file, 'w')
            for s in assembly_code:
                f.write('%s\n' %s)
            f.close()
        else:
            print('Error generating assembly code')