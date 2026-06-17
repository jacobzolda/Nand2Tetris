# -*- coding: utf-8 -*-
"""
Compiler backend for the Hack processor.
Translates from a stack-based intermediate representation language for the virtual machine to Hack assembly code.

Adds support for program flow and subroutines.

Author: Naga Kandasamy
Date modified: August 14, 2025


Student names(s): Jacob Zolda
Date modified: 28AUG25
"""
import os
import sys

STATIC_PREFIX = ""
line_number = 1

def generate_exit_code():
    """Generate epilogue code that places the program, upon completion, into 
    an infinite loop. 
    """
    s = []
    s.append('(ALL_DONE)')
    s.append('@ALL_DONE')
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
  

def generate_if_goto_code(label):
    """Generate code for the if-goto statement. 

    Behavior:
    
    1. Pop result of expression from stack.
    2. If result is non-zero, goto LABEL.
    
    """
    s = []
    s += [
        '@SP', 'M=M-1', 'A=M', 'D=M',   # D = pop()
        '@' + label, 'D;JNE'            # jump if non-zero
    ]
    return s

def generate_goto_code(label):
    """Generate assembly code for goto."""
    s = []
    s += ['@' + label, '0;JMP']
    return s

def generate_pseudo_instruction_code(label):   
    """Generate pseudo-instruction for label."""
    s = []
    
    s.append('(' + label + ')')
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

def generate_function_call_code(function, nargs, line_number):  
    """Generate preamble for function"""
    s = []
    n = int(nargs)
    ret = f'RET_{function}_{line_number}'

    # push return-address
    s += ['@' + ret, 'D=A', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']
    # push LCL
    s += ['@LCL', 'D=M', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']
    # push ARG
    s += ['@ARG', 'D=M', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']
    # push THIS
    s += ['@THIS', 'D=M', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']
    # push THAT
    s += ['@THAT', 'D=M', '@SP', 'A=M', 'M=D', '@SP', 'M=M+1']

    # ARG = SP - n - 5
    s += ['@SP', 'D=M', '@' + str(n + 5), 'D=D-A', '@ARG', 'M=D']
    # LCL = SP
    s += ['@SP', 'D=M', '@LCL', 'M=D']

    # goto function
    s += ['@' + function, '0;JMP']
    # (return-address)
    s += ['(' + ret + ')']
    return s

def generate_function_body_code(f, nvars):
    """Generate code for function f.
    f: name of the function, which should be located in a separate file called f.vm
    n: number of local variables declared within the function.
    """
    s = []
    # label
    s += ['(' + f + ')']
    # initialize k locals to 0
    for _ in range(nvars):
        s += ['@SP', 'A=M', 'M=0', '@SP', 'M=M+1']
    return s


def generate_function_return_code():
    """Generate assembly code for function return"""
    s = []

    s += ['// Copy LCL to temp register R14 (FRAME)']
    s += ['@LCL', 'D=M', '@R14', 'M=D']  # FRAME = LCL

    s += ['// Store return address in temp register R15 (RET)']
    # R13 = FRAME - 5
    s += ['@R14', 'D=M', '@5', 'D=D-A', '@R13', 'M=D']
    # RET = *(FRAME-5)
    s += ['@R13', 'A=M', 'D=M', '@R15', 'M=D']

    s += ['// Pop result from the working stack and move it to beginning of ARG segment']
    # *ARG = pop()
    s += ['@SP', 'M=M-1', 'A=M', 'D=M', '@ARG', 'A=M', 'M=D']
    # SP = ARG + 1
    s += ['@ARG', 'D=M+1', '@SP', 'M=D']

    s += ['// Restore THAT = *(FRAME - 1)']
    s += ['@R14', 'D=M', '@1', 'D=D-A', '@R13', 'M=D', '@R13', 'A=M', 'D=M', '@THAT', 'M=D']

    s += ['// Restore THIS = *(FRAME - 2)']
    s += ['@R14', 'D=M', '@2', 'D=D-A', '@R13', 'M=D', '@R13', 'A=M', 'D=M', '@THIS', 'M=D']

    s += ['// Restore ARG = *(FRAME - 3)']
    s += ['@R14', 'D=M', '@3', 'D=D-A', '@R13', 'M=D', '@R13', 'A=M', 'D=M', '@ARG', 'M=D']

    s += ['// Restore LCL = *(FRAME - 4)']
    s += ['@R14', 'D=M', '@4', 'D=D-A', '@R13', 'M=D', '@R13', 'A=M', 'D=M', '@LCL', 'M=D']

    s += ['// Jump to return address stored in R15 back to the caller code']
    s += ['@R15', 'A=M', '0;JMP']

    return s

def translate_vm_commands(tokens, line_number):
    """Translate a VM command into corresponding Hack assembly commands."""
    s = []
    
    if tokens[0] == 'push':
        s = generate_push_code(tokens[1], tokens[2])    # Generate code to push into stack
        
    elif tokens[0] == 'pop':
        s = generate_pop_code(tokens[1], tokens[2])     # Generate code to pop from stack
        
    elif tokens[0] == 'add' or tokens[0] == 'sub' \
         or tokens[0] == 'or' or tokens[0] == 'and':
        s = generate_arithmetic_or_logic_code(tokens[0])  # Generate code for ALU operation
        
    elif tokens[0] == 'neg' or tokens[0] == 'not':
        s = generate_unary_operation_code(tokens[0])    # Generate code for unary operations
        
    elif tokens[0] == 'eq' or tokens[0] == 'lt' or tokens[0] == 'gt':
        s = generate_relation_code(tokens[0], line_number)
    
    elif tokens[0] == 'label':
        s = generate_pseudo_instruction_code(tokens[1])
    
    elif tokens[0] == 'if-goto':
        s = generate_if_goto_code(tokens[1]) 
        
    elif tokens[0] == 'goto':
        s = generate_goto_code(tokens[1])
    
    elif tokens[0] == 'end':
        s = generate_exit_code()
        
    elif tokens[0] == 'set':
        s = generate_set_code(tokens[1], tokens[2])
        
    elif tokens[0] == 'function':
        s = generate_function_body_code(tokens[1], int(tokens[2]))
        
    elif tokens[0] == 'call':
        s = generate_function_call_code(tokens[1], tokens[2], line_number)
        
    elif tokens[0] == 'return':
        s = generate_function_return_code()
        
    else:
        print('translate_vm_commands: Unknown operation')           # Unknown operation 
    
    return s
    
def translate_file(input_file):
    """Translate VM file to Hack assembly code"""
    global line_number
    assembly_code = []
    assembly_code.append('// ' + input_file)
    
    with open(input_file, 'r') as f:
        for command in f:        
            # print("Translating line:", line_number, command)
            tokens = (command.rstrip('\n')).split()
            
            if not tokens:
                continue                                        # Ignore blank lines  
            
            if tokens[0] == '//':
                continue                                        # Ignore comment       
            else:
                s = translate_vm_commands(tokens, line_number)
                line_number = line_number + 1        
            if s:
                
                for i in s:
                    assembly_code.append(i)
            else:
                return False
            
    # Write translated commands to .i file
    file_name_minus_extension, _ = os.path.splitext(input_file)
    output_file = file_name_minus_extension + '.i'
    out = open(output_file, 'w')
    for s in assembly_code:
        out.write('%s\n' %s)
    out.close()
    print('Assembly file generated: ', output_file)
        
    return True

def run_vm_to_asm_translator(path):
    """Main translator code"""
    files = os.listdir(path)
    
    cwd = os.getcwd()
    os.chdir(path)
    
    if 'sys.vm' in files:
        idx = files.index('sys.vm')
        f = files.pop(idx)
        print('Translating:', f)
        status = translate_file(f)
        if status == False:
            print('Error translating ', f)
            return False
    else:
        print('Missing sys.vm file')
        return False
        
    if 'main.vm' in files:
        idx = files.index('main.vm')
        f = files.pop(idx)
        print('Translating:', f)
        status = translate_file(f)
        if status == False:
            print('Error translating ', f)
            return False
    else:
        print('Missing main.vm file')
        return False
    
    for f in files:
        print('Translating:', f)
        status = translate_file(f)
        if status == False:
            print('Error translating ', f)
            return False
    
    os.chdir(cwd)
    
    return True

def assemble_final_file(output_file, path):
    """Assemble final output file"""
    intermediate_files = []
    files = os.listdir(path)
    for f in files:
        if f.endswith('.i'):
            intermediate_files.append(f)
            
    cwd = os.getcwd()
    os.chdir(path)
    
    with open(output_file, 'w') as outfile:    
        idx = intermediate_files.index('sys.i')
        f = intermediate_files.pop(idx)
        with open(f, 'r') as infile:
            for line in infile:
                outfile.write(line)
        
        idx = intermediate_files.index('main.i')
        f = intermediate_files.pop(idx)
        with open(f, 'r') as infile:
            for line in infile:
                outfile.write(line)
        
        for f in intermediate_files:
            with open(f, 'r') as infile:
                for line in infile:
                    outfile.write(line)

    os.chdir(cwd)
    return True
    
def clean_intermediate_files(path):
    """Removes intermediate .i files from supplied path"""
    intermediate_files = []
    
    files = os.listdir(path)
    for f in files:
        if f.endswith('.i'):
            intermediate_files.append(f)
            
    cwd = os.getcwd()
    os.chdir(path)
    
    for f in intermediate_files:
        os.remove(f)
    
    os.chdir(cwd)
        

def clean_old_files(path):
    """Removes old files from supplied path"""
    old_files = []
    
    files = os.listdir(path)
    for f in files:
        if f.endswith('.asm') or f.endswith('.i') or f.endswith('.hack'):
            old_files.append(f)
            
    cwd = os.getcwd()
    os.chdir(path)
    
    for f in old_files:
        os.remove(f)
    
    os.chdir(cwd)
    
    
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: Python vm_translator_v2.py file-name.asm path-name")
        print("file-name.asm: assembly file to be generated by the translator")
        print("path-name: directory containing .vm source files")
        print("Example: Python vm_translator_v2.py factorial-final.asm ./factorial")
    else:
        output_file = sys.argv[1]
        path = sys.argv[2]
        clean_old_files(path)
        
        status = run_vm_to_asm_translator(path)
        if status == True:
            print('Intermediate assembly files were generated successfully');
            print('Generating final assembly file: ', output_file)
            assemble_final_file(output_file, path)
            # clean_intermediate_files(path)
        else:
            print('Error generating assembly code')