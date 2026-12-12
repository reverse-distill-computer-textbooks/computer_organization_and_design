# C · Mapping Control to Hardware

This appendix is an online supplement for the 2017 RISC-V edition.

## Learning outcomes

After this appendix you should be able to:

- Turn the single-cycle ALU-control and main-control truth tables into logic equations, using don't-cares, and explain why full opcode decoding is safer than minimal decoding.
- Specify a multicycle controller as a finite-state machine: states, Moore outputs, next-state function, and CPI per instruction class.
- Implement that FSM with a ROM (single or split) or with a PLA, and calculate the size of each.
- Replace explicit next-state logic with a sequencer (counter, dispatch ROMs, address-select logic) and size it.
- Write a short microprogram with symbolic fields, translate the fields to control signals, and compare horizontal and encoded microinstruction formats.

Prerequisites: the gate, PLA and ROM vocabulary of [Appendix A](a.md) and the single-cycle datapath and control of [Chapter 4](04.md).

## C.1 Separating the ISA from its controller

The ISA describes visible actions; control chooses the cycle-by-cycle signals that cause them. Write a resource inventory and a transition table before choosing implementation. A single-cycle design maximizes instruction work per cycle but may require duplicate hardware; a multicycle controller can share an ALU while taking several clocks.

Two kinds of control unit follow from that choice:

| Datapath | Control is | Implemented as | Inputs | Outputs |
|---|---|---|---|---|
| Single-cycle | combinational: a function of the instruction only | gates or PLA (C.2) | opcode, funct3, funct7 bit 30 | datapath control lines for this cycle |
| Multicycle | sequential: a finite-state machine | ROM, PLA, or sequencer + microcode (C.3–C.5) | opcode **and current state** | control lines for this cycle **and next state** |

The structure of the answer is always the same: write a truth table (or state table), then choose a technology to implement it. The technology choice is a trade-off of size, speed and ease of change.

## C.2 Deriving instruction signals from a truth table

A combinational decoder maps instruction fields and conditions into control signals without remembering earlier clocks. Encode defaults deliberately: an unrecognized instruction should not enable a register or memory write. For a tiny ALU selector, decide whether zero and carry are data outputs, control inputs, or both, then check the path for a combinational loop.

### Two-level decoding

Control in the Chapter 4 single-cycle datapath is split in two: the **main control** decodes the opcode and produces a 2-bit **ALUOp** plus the other control lines; a small **ALU control** combines ALUOp with funct fields to produce the 4-bit ALU operation (encoding from [Appendix A](a.md): 0000 AND, 0001 OR, 0010 add, 0110 subtract). Splitting keeps both blocks small and fast.

### ALU control: truth table to equations

Inputs: ALUOp1, ALUOp0, instruction bit 30 (the funct7 bit that distinguishes sub from add) and funct3 = I14 I13 I12.

| ALUOp1 | ALUOp0 | I30 | funct3 | Instruction | Operation (Op3 Op2 Op1 Op0) |
|---|---|---|---|---|---|
| 0 | 0 | X | XXX | ld, sd (address add) | 0010 |
| 0 | 1 | X | XXX | beq (compare by subtract) | 0110 |
| 1 | 0 | 0 | 000 | add | 0010 |
| 1 | 0 | 1 | 000 | sub | 0110 |
| 1 | 0 | 0 | 111 | and | 0000 |
| 1 | 0 | 0 | 110 | or | 0001 |

ALUOp = 11 never occurs, and only the four funct patterns shown occur when ALUOp = 10; everything else is a don't-care. Derive each output bit separately by asking "in which rows is this bit 1?":

- **Op3** is 0 in every row: Op3 = 0.
- **Op2** is 1 for beq (ALUOp0 = 1) and for sub (ALUOp1 = 1, I30 = 1). In the and/or rows I30 = 0, so I30 alone separates sub from the other R-type rows: **Op2 = ALUOp0 + ALUOp1·I30**.
- **Op1** is 1 for ld/sd, beq, add, sub; 0 for and/or. Every row with ALUOp1 = 0 is a 1, and among R-type rows the 0s are exactly those with funct3 bit 2 (I14) = 1: **Op1 = ALUOp1' + I14'**.
- **Op0** is 1 only for or. It must exclude and (funct3 111) and add/sub (funct3 000). I13 = 1 excludes add/sub; I12 = 0 excludes and: **Op0 = ALUOp1·I13·I12'**.

Check every row: ld/sd → Op2 = 0, Op1 = 1, Op0 = 0 → 0010 ✓. beq → 1, 1, 0 → 0110 ✓. add → 0, 1, 0 ✓. sub → 1, 1, 0 ✓. and → 0, 0, 0 ✓. or → 0, 0, 1 ✓. (All 36 specified input combinations were also checked by program.)

### Main control: truth table to equations

Opcodes (I6…I0): R-format 0110011, ld 0000011, sd 0100011, beq 1100011. (RV32I lw/sw share the ld/sd opcodes and differ only in funct3.)

| Signal | R-format | ld | sd | beq |
|---|---|---|---|---|
| ALUSrc | 0 | 1 | 1 | 0 |
| MemtoReg | 0 | 1 | X | X |
| RegWrite | 1 | 1 | 0 | 0 |
| MemRead | 0 | 1 | 0 | 0 |
| MemWrite | 0 | 0 | 1 | 0 |
| Branch | 0 | 0 | 0 | 1 |
| ALUOp1 | 1 | 0 | 0 | 0 |
| ALUOp0 | 0 | 0 | 0 | 1 |

**Step 1: one product term per instruction (full decode).**

```text
Rformat = I6'·I5·I4·I3'·I2'·I1·I0
Ld      = I6'·I5'·I4'·I3'·I2'·I1·I0
Sd      = I6'·I5·I4'·I3'·I2'·I1·I0
Beq     = I6·I5·I4'·I3'·I2'·I1·I0
```

**Step 2: each output is the OR of the instructions that assert it.**

```text
ALUSrc   = Ld + Sd           RegWrite = Rformat + Ld      MemRead = Ld
MemWrite = Sd                Branch   = Beq               MemtoReg = Ld   (X for sd, beq chosen as 0)
ALUOp1   = Rformat           ALUOp0   = Beq
```

This is a PLA with 7 inputs, 4 product terms and 8 outputs: (7 + 8) × 4 = 60 crosspoints. Ld and Sd differ only in I5, so ALUSrc = Ld + Sd collapses to the single term I6'·I4'·I3'·I2'·I1·I0.

**Step 3 (tempting but dangerous): minimal decode.** If you assume only these four opcodes ever arrive, bits I6, I5, I4 suffice: Rformat = I4, Ld = I5', Sd = I6'·I5·I4', Beq = I6, ALUSrc = I6'·I4'. Fewer gates, but every other opcode now aliases to something. For example addi (0010011) has I4 = 1 and I5 = 0, so it would assert *both* the Rformat and Ld terms: RegWrite = 1, MemRead = 1, MemtoReg = 1, ALUOp = 10, a meaningless mixture. With full decode an unknown opcode asserts nothing, so it cannot write a register or memory. Real designs decode fully and route unknown opcodes to an illegal-instruction exception.

## C.3 Adding remembered phases with a state machine

Use registers to hold the current phase, combinational logic to compute the next phase, and outputs that command the datapath. Moore outputs depend on state; Mealy outputs also depend on inputs and may react sooner, but their timing and stability must be analyzed. An instruction waiting on memory must preserve its destination and not commit twice.

### A companion multicycle RISC-V datapath

To have concrete numbers, this note uses a small multicycle datapath of its own (companion material) for ld/lw, sd/sw, R-format and beq. One memory holds instructions and data; one ALU does all arithmetic. Internal registers hold values between cycles: **IR** (instruction), **OldPC** (address of the current instruction, written together with IR), **MDR** (memory data), **A** and **B** (register-file outputs, written every cycle), **ALUOut** (ALU result, written every cycle). The immediate generator decodes the I, S or B immediate from IR by itself and outputs a byte offset.

Control signals (15 bits):

| Signal | Width | Effect when asserted / values |
|---|---|---|
| PCWrite | 1 | write PC unconditionally |
| PCWriteCond | 1 | write PC if ALU Zero = 1 |
| PCSource | 1 | 0: PC ← ALU result; 1: PC ← ALUOut |
| IorD | 1 | memory address: 0 = PC, 1 = ALUOut |
| MemRead, MemWrite | 1 + 1 | read / write memory (write data = B) |
| IRWrite | 1 | IR ← memory output, OldPC ← PC |
| MemtoReg | 1 | register write data: 0 = ALUOut, 1 = MDR |
| RegWrite | 1 | write register rd |
| ALUSrcA | 2 | ALU input A: 00 = PC, 01 = OldPC, 10 = A |
| ALUSrcB | 2 | ALU input B: 00 = B, 01 = constant 4, 10 = immediate |
| ALUOp | 2 | 00 add, 01 subtract, 10 use funct fields (C.2's ALU control) |

OldPC is needed because RISC-V branch offsets are relative to the branch's own address, but the PC has already advanced by 4 at the end of the fetch cycle.

### The state machine (Moore: outputs depend only on state)

| State | Name | Asserted / selected signals | Next state |
|---|---|---|---|
| S0 | Fetch | MemRead, IRWrite, IorD=0, ALUSrcA=PC, ALUSrcB=4, ALUOp=add, PCWrite, PCSource=0 | S1 |
| S1 | Decode | ALUSrcA=OldPC, ALUSrcB=imm, ALUOp=add (branch target into ALUOut early; A, B read) | ld/sd → S2; R → S6; beq → S8 |
| S2 | MemAddr | ALUSrcA=A, ALUSrcB=imm, ALUOp=add | ld → S3; sd → S5 |
| S3 | MemRead | MemRead, IorD=1 | S4 |
| S4 | LoadWB | RegWrite, MemtoReg=1 | S0 |
| S5 | MemWrite | MemWrite, IorD=1 | S0 |
| S6 | Execute | ALUSrcA=A, ALUSrcB=B, ALUOp=funct | S7 |
| S7 | ALUWB | RegWrite, MemtoReg=0 | S0 |
| S8 | Branch | ALUSrcA=A, ALUSrcB=B, ALUOp=sub, PCWriteCond, PCSource=1 | S0 |

Unlisted signals are 0 (write enables) or don't-care (mux selects). Cycles per instruction: **ld 5, sd 4, R-format 4, beq 3**. The decode state computes the branch target "speculatively" for every instruction because the ALU is otherwise idle then; in S8 the subtract sets Zero and the PC is written from ALUOut at the same clock edge at which ALUOut is overwritten, so it receives the target computed in S1.

This controller was checked by simulating the datapath cycle by cycle with exactly the table above and comparing the final registers and memory with a plain instruction-level model on a loop that sums four words: 26 instructions (4 loads, 14 R-format, 7 branches, 1 store) took 4·5 + 14·4 + 7·3 + 1·4 = 101 cycles, as predicted.

**Worked CPI.** With an instruction mix of 25% loads, 10% stores, 50% R-format and 15% branches, CPI = 0.25·5 + 0.10·4 + 0.50·4 + 0.15·3 = 1.25 + 0.40 + 2.00 + 0.45 = **4.1**. The multicycle machine wins only if its clock is more than 4.1 times faster than the single-cycle machine's (it never is in practice, which is why pipelining replaced it).

### Next-state equations

Encode S0…S8 in binary (S0 = 0000, …, S8 = 1000) and let NS3…NS0 be the next-state bits. Each transition to a nonzero state contributes a product term:

```text
t1 = S0                 (→ S1 = 0001)
t2 = S1 · (ld + sd)     (→ S2 = 0010)
t3 = S1 · Rformat       (→ S6 = 0110)
t4 = S1 · Beq           (→ S8 = 1000)
t5 = S2 · Ld            (→ S3 = 0011)
t6 = S2 · Sd            (→ S5 = 0101)
t7 = S3                 (→ S4 = 0100)
t8 = S6                 (→ S7 = 0111)

NS3 = t4
NS2 = t3 + t6 + t7 + t8
NS1 = t2 + t3 + t5 + t8
NS0 = t1 + t5 + t6 + t8
```

Here "S1" means the 4-bit minterm Q3'Q2'Q1'Q0 of the state register, and "Ld" is the opcode term from C.2. Transitions back to S0 contribute nothing (all bits 0), which also sends any unrecognised opcode back to Fetch. (A real design would go to an exception state.)

### ROM implementation and its size

Treat the controller as one truth table. Inputs: 4 state bits + 7 opcode bits = 11. Outputs: 15 control bits + 4 next-state bits = 19.

```text
Single ROM:   2^11 words × 19 bits                      = 38,912 bits
```

Most of that is wasted: the 15 control outputs depend only on the state (Moore machine), yet the single ROM repeats them for all 128 opcodes. Split it:

```text
Control-output ROM:  2^4  × 15 =   240 bits   (address = state)
Next-state ROM:      2^11 × 4  = 8,192 bits   (address = state, opcode)
Total                          = 8,432 bits   (about 4.6 times smaller)
```

Further, only states S1 and S2 look at the opcode, and only bits I6, I5, I4 distinguish the four classes. Using just those 3 bits: next-state ROM = 2⁷ × 4 = 512 bits, total 752 bits, at the cost of the aliasing problem described in C.2.

### PLA implementation and its size

A PLA needs one product term per distinct AND condition. The outputs need a term for each state in which they are asserted (S0…S8: 9 terms, since every state asserts something), and the next-state logic needs t1…t8, of which t1 = S0, t7 = S3 and t8 = S6 are already in the output set. Distinct terms = 9 + 5 = **14**. With 11 inputs and 19 outputs:

```text
PLA size ≈ (inputs + outputs) × terms = (11 + 19) × 14 = 420 crosspoints
```

compared with 8,432 ROM bits for the split ROM. (With only I6, I5, I4 as inputs: (7 + 19) × 14 = 364.) The PLA is much smaller because it exploits the sparseness of the table; the ROM is a full decoder and stores every combination. The ROM is easier to change and regular to lay out; minimising the PLA further (state encoding chosen so that states share terms, unused codes 1001–1111 as don't-cares) shrinks it more.

## C.4 Choosing next addresses rather than explicit arcs

A sequencer often advances a control address normally and selects another address after a condition or dispatch. A 16-entry store needs a 4-bit address; choosing its next value is separate from choosing datapath enables. This can regularize a controller built from many short routines, although an extra selector or lookup can constrain clock speed.

### Sequencer structure

Look at the next-state column again: most transitions are "go to the next-numbered state", "go back to Fetch", or "branch by opcode". A **sequencer** exploits that. The state register becomes a microprogram counter, and a 2-bit field **AddrCtl** stored with each state's outputs chooses the next address:

| AddrCtl | Next state | Used in |
|---|---|---|
| 0 | 0 (Fetch) | S4, S5, S7, S8 |
| 1 | Dispatch ROM 1 [opcode] | S1 |
| 2 | Dispatch ROM 2 [opcode] | S2 |
| 3 | current + 1 (incrementer) | S0, S3, S6 |

```text
                  +---> +1 ----------------------+
 state register --+                              |3
       ^          +---> control ROM --> datapath  v
       |                     | AddrCtl ---> [4-to-1 mux] ---> next state
       |   opcode --> Dispatch ROM 1 -------------^1
       |   opcode --> Dispatch ROM 2 -------------^2
       +----------------- constant 0 -------------^0
```

The states must be numbered so that "next" really is +1: S0→S1, S3→S4, S6→S7 are increments, which the numbering above already satisfies. Dispatch tables:

| Opcode | Dispatch ROM 1 | Dispatch ROM 2 |
|---|---|---|
| 0110011 R-format | S6 | — |
| 0000011 ld | S2 | S3 |
| 0100011 sd | S2 | S5 |
| 1100011 beq | S8 | — |

**Size.** Control ROM: 16 words (4-bit address) × (15 + 2) = 272 bits. Each dispatch ROM indexed by the full opcode: 2⁷ × 4 = 512 bits, so total 272 + 2 × 512 = **1,296 bits**, against 8,432 for the split ROM of C.3. Indexed by I6, I5, I4 only: 2 × 8 × 4 = 64, total 336 bits. The dispatch ROMs could equally be small PLAs. The cost is the incrementer and mux in the next-state path, which add delay.

## C.5 Turning micro-operations into concrete fields

Map each micro-operation to mutually compatible bits or encoded fields. A wide word needs more storage but can drive resources directly; a narrower encoding trades storage for decode logic. An example 32-word store of 20-bit words is 640 bits before any parity, alignment, or implementation overhead. Verify that simultaneous writes to one destination are disallowed.

### Microprogramming

When there are many states, drawing the FSM becomes error-prone. **Microprogramming** describes each state as a *microinstruction* written with symbolic fields, so the controller reads like a small program; the control ROM is then the assembled microprogram and the sequencer of C.4 is its program counter. Each field controls one group of related signals, which makes it impossible to write two conflicting values to one mux in the same microinstruction.

A field set for the companion datapath:

| Field | Values and the signals they mean |
|---|---|
| ALU | Add (ALUOp=00), Sub (01), Funct (10) |
| SRC1 | PC (ALUSrcA=00), OldPC (01), A (10) |
| SRC2 | B (ALUSrcB=00), 4 (01), Imm (10) |
| Register | WriteALU (RegWrite, MemtoReg=0), WriteMDR (RegWrite, MemtoReg=1) |
| Memory | Fetch (MemRead, IorD=0, IRWrite), ReadALU (MemRead, IorD=1), WriteALU (MemWrite, IorD=1) |
| PCWrite | ALU (PCWrite, PCSource=0), ALUOut-cond (PCWriteCond, PCSource=1) |
| Sequencing | Seq (AddrCtl=3), Fetch (0), Dispatch1 (1), Dispatch2 (2) |

A blank field asserts no write enables and leaves mux selects as don't-care.

### The microprogram

| Label | ALU | SRC1 | SRC2 | Register | Memory | PCWrite | Sequencing |
|---|---|---|---|---|---|---|---|
| Fetch | Add | PC | 4 | | Fetch | ALU | Seq |
| | Add | OldPC | Imm | | | | Dispatch1 |
| Mem1 | Add | A | Imm | | | | Dispatch2 |
| LD2 | | | | | ReadALU | | Seq |
| | | | | WriteMDR | | | Fetch |
| SD2 | | | | | WriteALU | | Fetch |
| Rformat1 | Funct | A | B | | | | Seq |
| | | | | WriteALU | | | Fetch |
| BEQ1 | Sub | A | B | | | ALUOut-cond | Fetch |

Read it as a program: Fetch, decode, then jump through dispatch table 1 to Mem1, Rformat1 or BEQ1; Mem1 jumps through dispatch table 2 to LD2 or SD2; every routine ends with "Fetch". The nine lines are exactly the nine states S0–S8 of C.3, and the dispatch tables map opcodes to the labels Mem1 (S2), Rformat1 (S6), BEQ1 (S8), LD2 (S3), SD2 (S5).

### Horizontal versus encoded microinstructions

- **Horizontal** (one bit per control line): 15 control bits + 2 sequencing bits = 17 bits per microinstruction; 9 microinstructions (16 locations with a 4-bit address) → 16 × 17 = 272 bits, as in C.4. No decoding delay.
- **Encoded (vertical)**: store each field as a small code and decode it: ALU 2 bits (3 values), SRC1 2, SRC2 2, Register 2 (none / WriteALU / WriteMDR), Memory 2 (none + 3), PCWrite 2 (none + 2), Sequencing 2 → 14 bits. Here the saving is small because the datapath has few signals; in a machine with hundreds of control lines, encoding saves a lot of ROM but adds a decoder after the ROM (extra delay) and forbids combinations the encoding cannot express.

### Hardwired versus microcoded

Microcode made complex instruction sets (with long multi-step instructions) manageable and allowed fixes by changing the ROM; its costs are the ROM access in every cycle and the temptation to add instructions that a simpler compiler-friendly ISA does not need. RISC designs, RISC-V included, use hardwired control in pipelined implementations; microcode survives in complex-ISA processors, typically only for rare, long instructions.

## C.6 Selecting control by cost and verification needs

Hardwired control suits regular actions with short timing paths; a table-driven approach can make varied instruction sequences easier to inspect. Compare storage, cycle count, path delay and update flexibility on the same instruction mix. The verification goal is unchanged: compare architectural commit traces, including reset and wait states.

### Comparison of the implementations for the companion controller

| Implementation | Next-state logic | Size (full 7-bit opcode) | Strengths | Weaknesses |
|---|---|---|---|---|
| Single ROM | in ROM | 38,912 bits | trivially regular | huge; repeats Moore outputs per opcode |
| Split ROM | ROM (state, opcode) | 240 + 8,192 = 8,432 bits | still regular, easy to change | next-state ROM mostly redundant |
| PLA | AND/OR planes | (11 + 19) × 14 = 420 | exploits sparseness, compact | harder to change; needs minimisation |
| Sequencer + dispatch ROMs | +1 / 0 / dispatch | 272 + 1,024 = 1,296 bits | microprogram view; easy to extend | incrementer + mux in the critical path |

### Common mistakes and exam traps

- **Op bits from the wrong rows.** Derive each ALU-control output bit separately from the rows where it is 1; then check every row, including ld/sd and beq.
- **Minimal decode aliases unknown opcodes.** Decoding only I6, I5, I4 makes addi assert both R-format and load signals. State the assumption, or decode fully.
- **Don't-care is not "0".** MemtoReg is X for sd and beq, but RegWrite and MemWrite are never don't-cares: a spurious write corrupts state.
- **ROM size counts all addresses**: 2^(state bits + input bits) × (output bits), whether or not the combination can occur. Split the ROM when outputs depend only on state.
- **PLA size counts distinct product terms**, shared between outputs: (inputs + outputs) × terms.
- **Sequencer numbering**: an "increment" transition only works if the states are numbered consecutively along that path.
- **RISC-V branch targets** are relative to the branch's own address, so a multicycle design that bumps PC in Fetch must keep OldPC.
- **Moore vs Mealy**: in a Moore controller the outputs of a state are the same in every cycle spent there; input-dependent outputs (Mealy) react in the same cycle but need extra timing care.

### Cheat sheet

```text
ALU control (ALUOp, I30, funct3):   Op3 = 0
                                    Op2 = ALUOp0 + ALUOp1·I30
                                    Op1 = ALUOp1' + I14'
                                    Op0 = ALUOp1·I13·I12'
Main control (full decode terms Rformat, Ld, Sd, Beq):
  ALUSrc = Ld+Sd   MemtoReg = Ld   RegWrite = Rformat+Ld   MemRead = Ld
  MemWrite = Sd    Branch = Beq    ALUOp1 = Rformat        ALUOp0 = Beq
Companion multicycle FSM: 9 states, 4 state bits, 15 control bits
  CPI: ld 5, sd 4, R 4, beq 3
ROM   = 2^(state bits + inputs) × (outputs + next-state bits)
Split = 2^(state bits) × outputs  +  2^(state bits + inputs) × next-state bits
PLA   = (inputs + outputs) × distinct product terms
Sequencer AddrCtl: 0 fetch, 1 dispatch 1, 2 dispatch 2, 3 increment
Microinstruction width: horizontal = #control lines + seq bits; encoded = Σ ceil(log2(values per field))
```

## C.7 Worked check on a memory handshake

A load enters Wait with register write disabled. Memory indicates completion in cycle 4, and the response can remain high in cycle 5. When should write enable fire?

**Answer:** One design captures the response during the Wait→Commit transition, writes once in Commit, and then leaves Commit even if ready stays high. Use a trace that holds ready for both cycles; a repeated write exposes a missing state or handshake boundary.

In the companion FSM this means: if memory may take several cycles, S3 gets a self-loop "stay in S3 while Ready = 0" and the transition to S4 happens on Ready = 1; the register write happens only in S4, and S4 always leaves to S0, so the write fires exactly once however long Ready stays high.

### Practice problems

**P1 (recall).** Why is control for the single-cycle datapath combinational, while control for a multicycle datapath must be sequential?

**Solution.** In the single-cycle design every control line has one value for the whole instruction, so it is a function of the instruction bits alone. In the multicycle design the same instruction needs different signal values in different cycles (for example ALUSrcA = PC in fetch, A in execute), so the controller must remember which step it is in: that memory is the state register.

**P2 (equations).** Extend the ALU-control table with xor (funct3 = 100, I30 = 0, ALU operation 0011 in a hypothetical ALU). Re-derive Op1 and Op0.

**Solution.** New row: ALUOp = 10, I30 = 0, funct3 = 100 → 0011. Op1 must now be 1 for funct3 100 as well, but 0 for 111 and 110; I14 no longer separates them. In the R-type rows Op1 = 1 for funct3 000 and 100, i.e. when I13 = 0 (111 and 110 have I13 = 1). So Op1 = ALUOp1' + I13'. Op0 = 1 for or (110) and xor (100): both have I12 = 0 and I14 = 1, while add/sub (000) has I14 = 0 and and (111) has I12 = 1. So Op0 = ALUOp1·I14·I12'. Check: and 111 → Op1 = 0, Op0 = 0 → 0000 ✓; or 110 → 0, 1 → 0001 ✓; xor 100 → 1, 1 → 0011 ✓; add 000 → Op1 = 1, Op0 = 0 → 0010 ✓; sub → 0110 ✓; ld/sd and beq unaffected because ALUOp1 = 0 forces Op1 = 1, Op0 = 0.

**P3 (main control).** Add `addi` (opcode 0010011) to the main control table. Which existing signals does it need, and what goes wrong with the 3-bit minimal decode?

**Solution.** addi reads rs1 and the I-immediate, adds, and writes rd: ALUSrc = 1, MemtoReg = 0, RegWrite = 1, MemRead = 0, MemWrite = 0, Branch = 0. ALUOp cannot be 10, because the ALU-control unit would then look at funct3 = 000 and I30, which is part of the immediate, and could pick subtract; use ALUOp = 00 (add), or add a new ALUOp code if andi/ori must also be supported. With the minimal decode, addi's I6 I5 I4 = 001 makes both Rformat = I4 = 1 and Ld = I5' = 1, so it would also assert MemRead and MemtoReg and pick the R-type ALUOp. A new full-decode term Addi = I6'I5'I4I3'I2'I1I0 is needed and added to ALUSrc and RegWrite.

**P4 (ROM sizing).** A multicycle controller has 13 states, uses all 7 opcode bits, and drives 18 control lines. Compute the single-ROM size and the split-ROM size.

**Solution.** 13 states need 4 state bits. Single ROM: 2^(4+7) × (18 + 4) = 2,048 × 22 = 45,056 bits. Split: control-output ROM 2⁴ × 18 = 288 bits; next-state ROM 2¹¹ × 4 = 8,192 bits; total 8,480 bits.

**P5 (PLA sizing).** In the companion controller, suppose S4 and S7 are merged into one state "Writeback" whose MemtoReg output is generated from the opcode (Mealy-style). How many states and product terms are there now, and what is the PLA size with the full opcode?

**Solution.** States: 8, still 4 bits. Output terms: one per state = 8, plus a term for MemtoReg = Writeback·Ld (opcode-dependent). Next-state terms: S0, S1·(ld+sd), S1·Rformat, S1·Beq, S2·Ld, S2·Sd, S3 (→ Writeback), S6 (→ Writeback); S0, S3, S6 are shared with output terms, leaving 5 new ones. Total 8 + 1 + 5 = 14 terms. PLA = (11 + 19) × 14 = 420, the same; the merge saved a state but the Mealy output needed a new term. (Next-state codes must be reassigned, which may change individual next-state equations but not the term count.)

**P6 (sequencer).** Using the sequencer of C.4, list the AddrCtl value stored with each of S0–S8, and give the sequence of states and cycle count for one sd followed by one beq.

**Solution.** S0: 3, S1: 1, S2: 2, S3: 3, S4: 0, S5: 0, S6: 3, S7: 0, S8: 0. sd: S0 → (+1) S1 → (dispatch 1) S2 → (dispatch 2) S5 → (0) S0: 4 cycles. beq: S0 → S1 → (dispatch 1) S8 → S0: 3 cycles. Total 7 cycles.

**P7 (microcode, multi-step).** Add `jal` (rd ← address of the jal + 4; PC ← address of the jal + J-immediate) to the microprogram. You may assume three small datapath additions: the immediate generator also produces the J-immediate; SRC2 gains a value "0" (a constant-zero ALU input); the PCWrite field gains a value "ALUOut" (PCWrite = 1 with PCSource = 1). Write the new microinstructions, the dispatch entry, and the CPI of jal.

**Solution.** After Fetch the PC already holds OldPC + 4, which is the link value; after the decode microinstruction ALUOut holds OldPC + Imm, which is the jump target. Both values exist, but the link is in the PC and must reach the register file through ALUOut, which currently holds the target. Do both moves at one clock edge:

| Label | ALU | SRC1 | SRC2 | Register | Memory | PCWrite | Sequencing |
|---|---|---|---|---|---|---|---|
| JAL1 | Add | PC | 0 | | | ALUOut | Seq |
| | | | | WriteALU | | | Fetch |

In JAL1 the ALU computes PC + 0. At the edge, PC ← ALUOut (the target) and ALUOut ← the old PC (the link) simultaneously; this is legal because edge-triggered registers all sample their pre-edge inputs. The second line writes ALUOut into rd. Dispatch ROM 1 maps opcode 1101111 to JAL1. CPI = Fetch + Decode + 2 = **4**. (Checked in the cycle-level model: a jal at address 4 with offset +8 writes 8 into x1 and continues at 12.)

[Exact-edition contents](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) · [Publisher companion](https://shop.elsevier.com/books/book-companion/9780128122754)
