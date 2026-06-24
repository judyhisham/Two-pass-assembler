import sys, os


script_dir = os.path.dirname(os.path.abspath(__file__))
input_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(script_dir, "Assembly_Code_Input.txt")

def err(msg, lc=""): print(msg + (f" ( Line {lc} )" if lc != "" else "")); sys.exit(0)
def parse(line):
    E = [x[:-1] if x.endswith(",") else x for x in line.strip().split() if x]
    for i, e in enumerate(E):
        if e[:2] == "//": return E[:i]
    return E


Opcodes = ["CLA","LAC","SAC","ADD","SUB","BRZ","BRN","BRP","INP","DSP","MUL","DIV","STP","DATA","START"]
AsmOp   = {"CLA":"0000","LAC":"0001","SAC":"0010","ADD":"0011","SUB":"0100","BRZ":"0101","BRN":"0110",
           "BRP":"0111","INP":"1000","DSP":"1001","MUL":"1010","DIV":"1011","STP":"1100"}
SymT, LitT, Vars, Decls, Code = [], [], [], [], []
lc = 0; stop = end = False


if not os.path.exists(input_path): err(f"Input file not found: {input_path}")
file = open(input_path, "r", encoding="utf-8")
for line in file:
    if line[:2] != "//" and line.strip() != "START": err("STARTError : 'START' statement is missing.", lc)
    elif line[:2] != "//": file.seek(0); break


needs_op = ["LAC","SAC","ADD","SUB","BRZ","BRN","BRP","INP","DSP","MUL","DIV"]
for line in file:
    if line[:2] == "//": continue
    E = parse(line)
    if not E: lc += 1; continue
    has_lbl = len(E) >= 2 and E[1] in Opcodes         
    op = E[1] if has_lbl else E[0]                    

    
    if (not has_lbl and len(E) >= 3 and E[0] in Opcodes) or (has_lbl and len(E) >= 4):
        err(f"TooManyOperandsError : Too many operands used for '{op}' opcode.", lc)
    if (not has_lbl and len(E) == 1 and op in needs_op) or (has_lbl and len(E) == 2 and op in needs_op):
        err(f"LessOperandsError : Less operands used for '{op}' opcode.", lc)
    if not stop:
        if not has_lbl and len(E) == 2 and E[0] not in Opcodes: err(f"InvalidOpcodeError : '{E[0]}' is an invalid opcode.", lc)
        if     has_lbl and len(E) == 3 and E[1] not in Opcodes: err(f"InvalidOpcodeError : '{E[1]}' is an invalid opcode.", lc)

    if len(E) == 3 and E[1] == "DATA": stop = True     
    if len(E) == 1 and E[0] == "END":                  
        end = True
        for i in range(len(LitT)):                     
            if LitT[i][1] == -1: LitT[i][1] = lc; lc += 1
        break

    if not stop:                                       
        for x in E:
            if x[:2] == "='": LitT.append([x, -1])    
        if has_lbl: SymT.append([E[0], lc, None, "Label"])   
        operand = E[-1]
        if (len(E) > 1 and [operand,None,None,"Variable"] not in SymT and operand != "CLA"
                and E[-2] not in ["BRP","BRN","BRZ"] and operand[:2] != "='"
                and operand[:3] != "REG" and not operand.isnumeric() and operand not in Opcodes):
            SymT.append([operand, None, None, "Variable"])    
    else:                                               
        if E[0] not in ("STP", "END"):
            if E[0] in Vars: err(f"DefinationError : Variable '{E[0]}' defined multiple times.", lc)
            Vars.append(E[0]); Decls.append((E[0], E[2]))
            if [E[0],None,None,"Variable"] not in SymT: err(f"RedundantDeclarationError : {E[0]} declared but not used.")
            loc = SymT.index([E[0],None,None,"Variable"])
            SymT[loc][1] = lc; SymT[loc][2] = E[2]     
    lc += 1


if not end: err(f"ENDError : 'END' statement is missing.", lc)
for x in SymT:
    if x[1] is None and x[3] == "Variable": err(f"UndefinedVariableError : Variable '{x[0]}' not defined.")


print(">>> Opcode Table <<<\n\nASSEMBLY OPCODE     OPCODE\n--------------------------")
[print(k.ljust(20) + v.ljust(6)) for k, v in AsmOp.items()]
print("--------------------------\n\n>>> Literal Table <<<\n\nLITERAL     ADDRESS\n-------------------")
[print(i[0].ljust(12) + str(i[1]).ljust(7)) for i in LitT]
print("-------------------\n\n>>> Symbol Table <<<\n\nSYMBOL          ADDRESS     VALUE     TYPE\n----------------------------------------------")
[print(i[0].ljust(16) + str(i[1]).ljust(12) + str(i[2]).ljust(10) + i[3].ljust(10)) for i in SymT]
print("----------------------------------------------\n\n>>> Data Table <<<\n\nVARIABLES     VALUE\n-------------------")
[print(i[0].ljust(14) + str(i[1]).ljust(10)) for i in Decls]
print("-------------------\n\n>>> MACHINE CODE <<<\n")


file.seek(0)
def sym(n): return next((str(s[1]).rjust(2,"0") for s in SymT if s[0] == n), "00")
def lit(n): return next((str(l[1]).rjust(2,"0") for l in LitT if l[0] == n), "00")
def emit(c): Code.append(c); print(c)

for line in file:
    if line[:2] == "//": continue
    E = parse(line)
    if not E or E[0] == "START": continue
    if len(E) == 3 and E[1] == "DATA": break           
    has_lbl  = len(E) >= 2 and E[1] in AsmOp
    laddr    = sym(E[0]) if has_lbl else "00"          
    op       = E[1] if has_lbl else E[0]
    operand  = (E[2] if has_lbl else E[1]) if len(E) > (2 if has_lbl else 1) else None
    if op not in AsmOp: continue
    p = f"{laddr} {AsmOp[op]} "                       
    if   op in ("STP","CLA") or operand is None: emit(f"{laddr} {AsmOp[op]} 00 00 00")
    elif operand[:2] == "='":                    emit(f"{p}00 00 {lit(operand)}")
    elif op in ("BRP","BRN","BRZ"):              emit(f"{p}{sym(operand)} 00 00")
    elif operand[:3] == "REG":                   emit(f"{p}00 {operand[-1].rjust(2,'0')} 00")
    else:                                        emit(f"{p}00 00 {sym(operand)}")

file.close()
with open(os.path.join(script_dir, "Machine Code.txt"), "w") as f:
    f.write("------------\nMACHINE CODE\n------------\n\n" + "\n".join(Code))
