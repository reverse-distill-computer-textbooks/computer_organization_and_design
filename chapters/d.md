# D · A Survey of RISC Architectures for Desktop, Server, and Embedded Computers

This appendix is an online supplement for the 2017 RISC-V edition.

## Learning outcomes

After this appendix you should be able to:

- Describe what RISC-V, MIPS, ARMv7 (A32), ARMv8 (AArch64), Power and SPARC have in common (load/store, fixed-length encodings, large register files) and where they differ.
- Compare their addressing modes, instruction formats, immediate sizes and branch ranges, and compute an effective address or branch target in each.
- Explain the four ways ISAs make conditional decisions (compare-and-branch, set-on-compare, a single set of condition codes, multiple condition fields) and translate a condition between them.
- Name the distinctive instructions of each architecture (delay slots, conditional execution, register windows, condition-register fields, conditional select, load/store pair, …) and say what problem each solves.
- Translate a small routine between RISC-V and AArch64 (and MIPS), count static size and dynamic instructions, and say what such counts do and do not prove.

Assembly here is original and illustrative. RISC-V examples use RV32I (RV64I differs only in register width and a few extra word instructions); the other ISAs use their usual assembler syntax.

## D.1 Comparing historical architectural choices

Use this survey to compare choices that recur across instruction sets: operand location, instruction density, arithmetic lanes and compatibility. “Unique” is relative to this historical survey, not a claim about every later implementation. ISA features also do not guarantee actual implementation speed; compare representative compiled workloads under stated models.

### What the RISC family shares

All of these are **load/store** architectures: arithmetic operates on registers only, and memory is touched only by loads and stores. All use **fixed-length 32-bit instructions** in their base form (with optional 16-bit compact encodings), **register + displacement** addressing, about 32 general registers (16 in ARMv7), and simple instructions that pipeline well ([Chapter 4](04.md)). They differ mainly in how they encode immediates, how branches decide, and which specialised instructions they added.

### Five-plus-one architecture overview

| Feature | RISC-V (RV32I/RV64I) | MIPS (32/64, classic) | ARMv7 (A32) | ARMv8 AArch64 (A64) | Power (PowerPC) | SPARC (v8/v9) |
|---|---|---|---|---|---|---|
| Integer registers | 32, x0 = 0 | 32, $0 = 0 | 16; r15 is the PC, r14 LR, r13 SP | 31 (X0–X30) + register 31 = zero or SP by context | 32 (r0 reads as 0 only as a base/addi source) | 32 visible: 8 globals (%g0 = 0) + 24 in a sliding window |
| Base instruction size | 32 bits (16 with C extension) | 32 (16 with MIPS16) | 32 (Thumb: 16/32) | 32 only | 32 | 32 |
| ALU immediate | 12-bit signed | 16-bit (sign-ext. for add, zero-ext. for logic) | 8 bits rotated by an even amount | 12-bit (optionally << 12); logic uses "bitmask" patterns | 16-bit | 13-bit signed |
| Large constant | lui (20) + addi (12) | lui (16) + ori (16) | movw + movt (16 + 16) | movz + movk (16-bit chunks) | lis (addis) + ori | sethi (22) + or (10) |
| Decisions | compare-and-branch on two registers; slt | beq/bne on two registers, others vs zero; slt | condition flags NZCV; almost every instruction conditional | flags NZCV; B.cond, CBZ, TBZ, CSEL | 8 condition-register fields | flags (icc, plus xcc in v9) |
| Branch delay slot | no | yes (before Release 6) | no | no | no | yes, with annul bit |
| PC-relative branch base | branch address | branch address + 4 | branch address + 8 | branch address | branch address | branch address |

### Original design goals in one line each

- **MIPS**: the classic "simple and fast" pipeline ISA; exposed pipeline details (delay slots) to software.
- **ARMv7**: code density and low power for embedded systems; packs extra work (conditions, shifts) into each instruction.
- **AArch64**: a clean 64-bit redesign that removed ARMv7 features that complicate fast out-of-order implementations.
- **Power**: high-performance servers and workstations; rich condition handling and loop support.
- **SPARC**: cheap procedure calls via register windows.
- **RISC-V**: an open, modular ISA with a small frozen base (RV32I/RV64I) plus optional standard extensions (M multiply/divide, A atomics, F/D floating point, C compressed, V vector, …), deliberately avoiding features that tie the ISA to one implementation style.

## D.2 Matching addressing and layout to the workload

Register plus displacement suits stack and object fields; indexed forms can reduce address instructions on array workloads. Fixed formats can simplify decoding while variable or compact encodings reduce code size. For base address 96 and byte displacement 12 the effective address is 108; do not multiply an offset by word size unless the ISA specifies scaling.

### Data addressing modes

| Mode | Meaning | RISC-V | MIPS | ARMv7 | AArch64 | Power | SPARC |
|---|---|---|---|---|---|---|---|
| Register + displacement | EA = R + imm | ✓ 12-bit signed | ✓ 16-bit | ✓ ±12-bit (8-bit for halfword/signed-byte loads) | ✓ unsigned 12-bit **scaled by access size**, or signed 9-bit unscaled (LDUR) | ✓ 16-bit | ✓ 13-bit |
| Register + register (indexed) | EA = R1 + R2 | ✗ (add first) | ✗ for integer loads | ✓, R2 optionally shifted | ✓, R2 optionally shifted by access size or sign/zero-extended | ✓ (X-form) | ✓ |
| Update / pre-index | EA = R + imm; R ← EA | ✗ | ✗ | ✓ `[Rn, #imm]!` | ✓ `[Xn, #imm]!` | ✓ "update" forms (lwzu) | ✗ |
| Post-index | EA = R; R ← R + imm | ✗ | ✗ | ✓ `[Rn], #imm` | ✓ `[Xn], #imm` | ✗ | ✗ |
| PC-relative data | EA = PC + imm | auipc + offset | ✗ (MIPS32 pre-R6) | ✓ literal loads | ✓ literal loads, ADR/ADRP | ✗ (classic) | ✗ |
| Multiple / pair | several registers | ✗ | ✗ | ✓ LDM/STM (any register list) | ✓ LDP/STP (two registers) | ✓ lmw/stmw | ✗ (ldd: pair) |

RISC-V's choice is the extreme of minimalism: one data addressing mode. Indexed or auto-increment addressing saves an instruction per access in loops, but needs a second register read port (indexed) or a second register write port (update forms), which complicates pipelines.

**Worked effective addresses.** Base register = 0x2000, index register = 3:

- RISC-V `lw t0, 12(a0)`: EA = 0x2000 + 12 = 0x200C. Index needs `slli t1, a1, 2; add t1, a0, t1; lw t0, 0(t1)`, i.e. 0x2000 + 3·4 = 0x200C in three instructions.
- AArch64 `ldr w0, [x0, #12]`: the unsigned offset field holds 12 / 4 = 3, scaled back to 12 by the 4-byte access: EA = 0x200C. Indexed: `ldr w0, [x0, x1, lsl #2]` → 0x2000 + 3 << 2 = 0x200C in one instruction. The scaled field reaches 4095 × 4 = 16,380 bytes for words.
- ARMv7 post-index `ldr r0, [r1], #4` with r1 = 0x2000: loads from 0x2000, then r1 becomes 0x2004.
- Power `lwzu r3, 8(r4)` with r4 = 0x2000: loads from 0x2008 and sets r4 = 0x2008.

### Instruction formats (field widths in bits, most significant first)

```text
RISC-V R   funct7(7) rs2(5) rs1(5) funct3(3) rd(5) opcode(7)
RISC-V I   imm[11:0](12)    rs1(5) funct3(3) rd(5) opcode(7)
RISC-V S   imm[11:5](7) rs2(5) rs1(5) funct3(3) imm[4:0](5) opcode(7)
MIPS R     op(6) rs(5) rt(5) rd(5) shamt(5) funct(6)
MIPS I     op(6) rs(5) rt(5) immediate(16)
MIPS J     op(6) target(26)
ARMv7 DP   cond(4) 00 I(1) opcode(4) S(1) Rn(4) Rd(4) operand2(12)
A64 ADDimm sf(1) op(1) S(1) class(6) sh(1) imm12(12) Rn(5) Rd(5)
A64 ADDreg sf(1) op(1) S(1) class(5) shift(2) 0 Rm(5) imm6(6) Rn(5) Rd(5)
Power D    opcode(6) RT(5) RA(5) D(16)
Power X    opcode(6) RT(5) RA(5) RB(5) XO(10) Rc(1)
SPARC 3    op(2) rd(5) op3(6) rs1(5) i(1) simm13(13)   [or, with i=0: unused(8) rs2(5)]
```

Observations an exam may ask for:

- **Register field position.** RISC-V keeps rs1, rs2 and rd in the same bit positions in every format that has them, and the immediate's sign bit is always instruction bit 31, so register reading and sign extension can start before decoding finishes. MIPS puts the destination in rd for R-format but in rt for I-format.
- **Register count vs field width.** ARMv7's 4-bit register fields (16 registers) leave room for the 4-bit condition field and the 12-bit flexible operand; the 5-bit fields of the others give 32 registers.
- **Immediate philosophy.** ARMv7 encodes 8 significant bits plus a 4-bit rotation (rotate right by twice the field), so 0xFF000000 and 0x104 are encodable but 0x101 is not. AArch64's logical instructions encode repeating bit patterns ("bitmask immediates"), so masks such as 0x00FF00FF00FF00FF fit in one instruction.
- **Branch reach** comes from the displacement width times the scale:

| Branch | Displacement | Range (bytes) |
|---|---|---|
| RISC-V beq/bne/… | 12 bits × 2 | −4,096 to +4,094 |
| RISC-V jal | 20 bits × 2 | ±1 MiB |
| MIPS beq | 16 bits × 4 | −131,072 to +131,068 (from branch + 4) |
| ARMv7 B/BL | 24 bits × 4 | ±32 MiB (from branch + 8) |
| AArch64 B.cond, CBZ | 19 bits × 4 | ±1 MiB |
| AArch64 TBZ | 14 bits × 4 | ±32 KiB |
| AArch64 B/BL | 26 bits × 4 | ±128 MiB |
| Power bc / b | 14 / 24 bits × 4 | ±32 KiB / ±32 MiB |
| SPARC Bicc / CALL | 22 / 30 bits × 4 | ±8 MiB / ±2 GiB |

RISC-V scales by 2, not 4, so that branch targets can also reach 16-bit instructions of the C extension; the price is half the reach of an equally wide word-scaled field.

### Worked: building the 32-bit constant 0xDEADBEEF

| ISA | Sequence | Why |
|---|---|---|
| RISC-V | `lui t0, 0xDEADC` then `addi t0, t0, -273` | addi sign-extends its 12 bits. The low part 0xEEF = 3,823 ≥ 2,048 reads as 3,823 − 4,096 = −273, so the upper part is rounded up from 0xDEADB to 0xDEADC: 0xDEADC000 − 273 = 0xDEADBEEF. |
| MIPS | `lui $t0, 0xDEAD` then `ori $t0, $t0, 0xBEEF` | ori zero-extends, so no adjustment. |
| ARMv7 | `movw r0, #0xBEEF` then `movt r0, #0xDEAD` | movt writes the top half and keeps the bottom. |
| AArch64 | `movz w0, #0xBEEF` then `movk w0, #0xDEAD, lsl #16` | movk "keeps" the other bits. |
| Power | `lis r3, 0xDEAD` then `ori r3, r3, 0xBEEF` | ori zero-extends. |
| SPARC | `sethi %hi(0xDEADBEEF), %g1` then `or %g1, %lo(0xDEADBEEF), %g1` | sethi sets the top 22 bits (0x37AB6F), or adds the low 10 (0x2EF). |

## D.3 Establishing a small load/store baseline

Use a core of integer arithmetic, comparisons, branches and explicit memory loads and stores to identify what an extension changes. Evaluating A[i]+1 in memory may require address formation, a load, increment and store. A shorter assembly sequence is useful only if it preserves memory ordering and the same numerical meaning.

### The common core

Every ISA in the survey has: add/subtract (register and immediate), AND/OR/XOR, shifts (logical left/right, arithmetic right), a compare that produces a register value or flags, loads and stores of bytes, halfwords and words (with signed and unsigned narrow loads), conditional branches, a jump, and jump-and-link plus jump-register for calls and returns. Multiply/divide is in the base of most, but an optional extension (M) in RISC-V.

### Worked translation: sum an array of n 32-bit integers

C: `int sum(const int *a, int n) { int s = 0; for (int i = 0; i < n; i++) s += a[i]; return s; }`. Arguments arrive in a0/a1 (RISC-V) and x0/w1 (AArch64); the result returns in a0 / w0.

**RISC-V (RV32I)**

```asm
sum:    li    a2, 0            # s = 0                    (addi a2, x0, 0)
        beq   a1, x0, done     # n == 0: skip the loop
loop:   lw    a3, 0(a0)        # a3 = *a
        add   a2, a2, a3       # s += *a
        addi  a0, a0, 4        # a++ (pointer moves 4 bytes)
        addi  a1, a1, -1       # n--
        bne   a1, x0, loop     # repeat while n != 0
done:   mv    a0, a2           # return s                 (addi a0, a2, 0)
        ret                    #                          (jalr x0, 0(ra))
```

**AArch64**

```asm
sum:    mov   w2, #0           // s = 0
        cbz   w1, done         // n == 0: skip (compare-and-branch on zero, no flags)
loop:   ldr   w3, [x0], #4     // w3 = *a, then a += 4 (post-index)
        add   w2, w2, w3       // s += *a
        subs  w1, w1, #1       // n--, and set flags
        b.ne  loop             // repeat while Z flag clear
done:   mov   w0, w2           // return s
        ret                    // branch to address in x30
```

**Line-by-line differences.** (1) AArch64's post-index load folds the pointer increment into the load; RISC-V needs a separate addi. (2) AArch64 decrements with `subs`, which sets the flags as a side effect, and branches on the Z flag; RISC-V has no flags, so its bne compares the register with x0 directly. (3) Both have a zero-test branch that needs no compare (`beq a1, x0` / `cbz w1`).

**Counts (checked by executing both versions on a model for n = 0…6).**

| | Static instructions | Bytes | Dynamic instructions for n ≥ 0 | n = 4 |
|---|---|---|---|---|
| RISC-V RV32I | 9 | 36 | 5n + 4 | 24 |
| RISC-V with C extension | 9 | 18 | 5n + 4 | 24 |
| AArch64 | 8 | 32 | 4n + 4 | 20 |

With the registers chosen above (a0–a3 are x10–x13, inside the x8–x15 range the compressed loads and branches can name), every RISC-V instruction has a 16-bit form (c.li, c.beqz, c.lw, c.add, c.addi, c.addi, c.bnez, c.mv, c.jr), so the C extension halves the code to 18 bytes. With the array {5, −2, 40, 7} both return 50. Fewer dynamic instructions for AArch64 does **not** prove it is faster: the post-index load needs a second register write, and the CPI and clock rate of the implementations decide the time ([Chapter 1](01.md)).

**MIPS aside: the same loop with a delay slot.**

```asm
sum:    addu  $v0, $zero, $zero   # s = 0
        beq   $a1, $zero, done
        nop                       # delay slot (nothing useful to put here)
loop:   lw    $t0, 0($a0)
        addiu $a1, $a1, -1        # independent work between load and use
        addu  $v0, $v0, $t0
        bne   $a1, $zero, loop
        addiu $a0, $a0, 4         # delay slot: executes on every iteration
done:   jr    $ra
        nop                       # delay slot of the return
```

The instruction after each branch always executes. The compiler moved the pointer increment into the loop branch's slot, so the loop body is still 5 instructions; the total is 5n + 5 dynamic instructions (two wasted nops).

## Conditional branches and condition codes compared

Four models of "making a decision" appear in the survey:

| Model | How a < b is tested | ISAs |
|---|---|---|
| Compare-and-branch on registers | one instruction: `blt a, b, L` | RISC-V (all six relations, signed and unsigned); MIPS only beq/bne between two registers |
| Set-on-compare, then branch on register | `slt t, a, b` then `bne t, zero, L` | MIPS, RISC-V (slt/sltu), Alpha (cmplt) |
| One set of condition codes | `cmp a, b` sets N, Z, C, V; then `blt L` reads them | ARMv7, AArch64, SPARC, x86 |
| Several condition fields | `cmpw cr1, a, b` writes field 1; `blt cr1, L` reads it | Power (eight 4-bit fields LT, GT, EQ, SO) |

### Condition codes in detail (ARM style)

After `cmp a, b` (computes a − b and discards it): **N** = result negative, **Z** = result zero, **C** = carry out, which for subtraction on ARM means **no borrow** (a ≥ b unsigned), **V** = signed overflow. The branch conditions are Boolean functions of these bits:

| Condition | Meaning | Flags |
|---|---|---|
| EQ / NE | equal / not equal | Z = 1 / Z = 0 |
| LT / GE | signed less / greater-or-equal | N ≠ V / N = V |
| GT / LE | signed greater / less-or-equal | Z = 0 and N = V / Z = 1 or N ≠ V |
| LO (CC) / HS (CS) | unsigned lower / higher-or-same | C = 0 / C = 1 |
| HI / LS | unsigned higher / lower-or-same | C = 1 and Z = 0 / C = 0 or Z = 1 |
| MI / PL, VS / VC | negative / non-negative, overflow / none | N, V |

**Why LT is N ≠ V:** if the subtraction did not overflow, the sign N is the true sign of a − b; if it overflowed, the true sign is the opposite of N. So "a − b is truly negative" is N ⊕ V. This is the same fix as the slt overflow correction in [Appendix A](a.md).

On SPARC, flags are written only by instructions with a `cc` suffix (addcc, subcc); on ARM only by those with an `S` suffix (and by cmp/cmn/tst/teq); on Power only by compares and "record" forms (an instruction with a trailing dot, e.g. `add.`, writes field CR0). In x86 nearly every ALU instruction writes the flags.

**Trade-offs.** Condition codes let one compare feed several branches and make multi-word arithmetic easy (add-with-carry), but they are an extra piece of implicit state that every instruction may write, which creates dependences that out-of-order hardware must rename. Compare-and-branch needs no hidden state, at the cost of reading two registers and comparing in the branch itself; RISC-V and MIPS designers judged that cheaper. Multiple CR fields (Power) let independent comparisons coexist without overwriting each other.

### Worked: translate "if (x < y) goto L" signed and unsigned

| ISA | Signed | Unsigned |
|---|---|---|
| RISC-V | `blt a0, a1, L` | `bltu a0, a1, L` |
| MIPS | `slt $t0, $a0, $a1` ; `bne $t0, $zero, L` (+ delay slot) | `sltu …` ; `bne …` |
| ARMv7 / AArch64 | `cmp r0, r1` ; `blt L` (A64: `b.lt L`) | `cmp` ; `blo L` (A64: `b.lo L`) |
| Power | `cmpw cr0, r3, r4` ; `blt cr0, L` | `cmplw cr0, r3, r4` ; `blt cr0, L` |
| SPARC | `subcc %o0, %o1, %g0` (alias `cmp`) ; `bl L` ; delay slot | `cmp` ; `blu L` ; delay slot |

On Power, signedness lives in the compare (cmpw vs cmplw) and the branch just reads LT; on ARM and SPARC it lives in the branch condition (LT vs LO); on RISC-V in the branch opcode itself.

## D.4 Processing independent packed lanes

Multimedia extensions often place several small lanes in one wide register and operate on them in parallel. With four 8-bit lanes, four samples can be handled together in one packed operation, ignoring loads and tails. Saturation clips 250+20 to 255, while ordinary 8-bit wrap gives 14; choose the arithmetic the application expects.

Historical examples: MIPS MDMX, SPARC VIS, PA-RISC MAX, Alpha MVI, PowerPC AltiVec, ARM NEON, x86 MMX/SSE. Typical operations: packed add/subtract with wraparound or saturation (unsigned saturates to 0…255 for bytes, signed to −128…127), packed multiply and multiply-add, min/max, absolute difference (motion estimation), pack/unpack and shuffles. A 64-bit register holds 8 bytes or 4 halfwords; the carry chain is simply broken at lane boundaries. RISC-V takes a different route in its vector extension (V): instead of a fixed lane count it lets software ask the hardware how many elements fit (vector-length-agnostic code), so the same binary runs on narrow and wide implementations.

**Worked.** Packed unsigned byte add of 0xF0_10_7F_FA and 0x20_F5_01_14: lane by lane 0xF0 + 0x20 = 0x110, 0x10 + 0xF5 = 0x105, 0x7F + 0x01 = 0x80, 0xFA + 0x14 = 0x10E. Wraparound result: 0x10_05_80_0E. Saturating result: 0xFF_FF_80_FF. A plain 32-bit add would instead give 0x1105_810E (after discarding the carry out of bit 31), because the carries cross lane boundaries and corrupt the neighbouring bytes.

## D.5 Matching signal-processing operations to kernels

Embedded DSP extensions may favor multiply–accumulate, saturation, and rounding. In a four-tap filter, four separate multiplies plus three adds can be expressed as four accumulation steps from zero if the numeric contract matches. Check accumulator width and rounding point before claiming that fused or wider arithmetic is bit-for-bit equivalent.

**Fixed-point (Q15) arithmetic** is the usual DSP number format: a 16-bit signed integer v represents v / 2¹⁵, so the range is −1 to just under +1. Multiplying two Q15 numbers gives a Q30 product in 32 bits; shifting right by 15 returns to Q15. Example: 0.5 × 0.75 → 16,384 × 24,576 = 402,653,184; >> 15 = 12,288 = 0.375 ✓. The single overflow case is (−1) × (−1): (−32,768 × −32,768) >> 15 = 32,768, which does not fit, so DSP multiply instructions saturate it to 32,767. Accumulators are made wider than the products (guard bits) so that a long sum of products cannot overflow before the final rounding. ARMv7's DSP additions (saturating add, 16×16 multiply-accumulate variants) and SuperH's MAC instruction are examples.

## D.6 Looking for recurring additions beyond the baseline

Count leading zeros, conditional selection, and additional bit manipulations can replace short instruction sequences on some ISAs. The useful test is a repeated kernel: compare total instructions, extra temporaries, and corner-case definitions. A compiler may need a feature test because a base ISA name does not guarantee that every extension exists.

| Operation | Where it appears | Base RISC-V substitute |
|---|---|---|
| Count leading zeros | ARM CLZ, Power cntlzw, MIPS32 clz | loop or binary search (later Zbb extension adds clz) |
| Conditional move / select | Alpha CMOV, SPARC v9 MOVcc, AArch64 CSEL, Power isel | branch, or the 5-instruction mask trick below (later Zicond adds czero) |
| Rotate / bit-field insert/extract | Power rlwinm/rlwimi, AArch64 UBFM/BFM, PA-RISC extract/deposit | shift-and-mask sequences |
| Multiply-add | AArch64 MADD, ARM MLA, Power fused FP madd | mul + add (M extension) |
| Reverse subtract | ARM RSB | sub with swapped operands (RISC-V has no immediate-minus-register form) |

**Worked: max(a, b) signed.**

```asm
# RISC-V RV32I, branchless (no conditional select in the base ISA)
max:    slt   t0, a0, a1        # t0 = (a < b) ? 1 : 0
        sub   t1, x0, t0        # t1 = all ones if a < b, else 0
        xor   t2, a0, a1        # t2 = a ^ b
        and   t2, t2, t1        # t2 = (a ^ b) if a < b, else 0
        xor   a0, a0, t2        # a ^ (a ^ b) = b, or a ^ 0 = a
        ret
```

```asm
// AArch64
max:    cmp   w0, w1
        csel  w0, w1, w0, lt    // w0 = (w0 < w1) ? w1 : w0
        ret
```

```asm
@ ARMv7
max:    cmp   r0, r1
        movlt r0, r1            @ executes only if r0 < r1 (signed)
        bx    lr
```

The RISC-V trick was checked on 10,000 random signed pairs. A single taken/not-taken branch would be shorter (blt + mv) but can mispredict; the select versions never branch. **Count leading zeros example:** clz(0x00F00000) = 8, because the highest set bit is bit 23 and 31 − 23 = 8.

## D.7 Recognizing wide MIPS architectural operations

MIPS-64 broadens integer operations and addresses relative to a narrower baseline; instructions with different width behavior can coexist. When moving a calculation, check sign extension from word-sized results and which load instruction extends a field. Doubling register width does not double a program’s memory throughput or change the number of bytes in a stored field.

MIPS-64 adds doubleword instructions (daddu, dsub, dsll, ld, sd) and keeps the 32-bit ones, whose results are sign-extended to 64 bits; lwu loads a word with zero extension. RV64I made exactly the same choice: addw, subw, sllw etc. compute on the low 32 bits and sign-extend, and lw sign-extends while lwu zero-extends. **Worked:** the word 0x80000000 loaded by `lw` into a 64-bit register becomes 0xFFFFFFFF80000000 (−2³¹); loaded by `lwu` it becomes 0x0000000080000000 (+2³¹). AArch64 handles widths differently: writing a 32-bit W register zero-fills the upper 32 bits of the X register, and sign extension is explicit (ldrsw, sxtw).

## D.8 Relating Alpha's design choices to generated code

Alpha is a useful historical case of a 64-bit ISA with relatively simple operations and explicit handling of several low-level tasks. Earlier versions and later extensions differ, so code written for one machine should not assume all load sizes or operations exist on another. Check how the compiler handles narrower fields before attributing speed to width alone.

Key facts: 32 integer registers (R31 reads as zero) and 32 floating-point registers (F31 = 0); no condition codes; branches test one register against zero (equal, less, greater-or-equal, low bit set/clear, …), comparisons write 0/1 into a register like slt, and conditional moves (CMOVxx) avoid short branches. The first implementations had no byte or halfword loads/stores: narrow data was handled with 64-bit loads plus extract/insert/mask instructions, until a later extension added them. Lesson for the exam: an ISA can be "simpler" in a way that costs instructions on common code (string handling), and the designers later reversed the decision.

## D.9 Accounting for SPARC v9 register windows

Register windows let calls expose overlapping caller and callee register names, which can reduce ordinary save/restore traffic. Deeper call chains can require spill and fill support, so avoid assuming calls have a fixed memory cost. The calling convention still matters when comparing hand code, compiler output, and operating-system behavior.

At any moment a procedure sees %g0–%g7 (globals, shared by all), %o0–%o7 (outs: arguments to callees), %l0–%l7 (locals) and %i0–%i7 (ins: its own arguments). `save` (normally the first instruction of a procedure) moves to a new window: the caller's outs become the callee's ins, and the callee gets fresh locals and outs. `restore` moves back. So arguments are passed in registers with no copying, and locals need no saving. When every physical window is in use, the next `save` traps and the operating system spills one window (16 registers: 64 bytes in 32-bit SPARC, 128 bytes in 64-bit v9) to the stack; returning into a spilled window triggers a fill. Calls are therefore cheap on average but have a variable cost; deep recursion and context switches (which must save all windows) pay more. Other SPARC specifics: 13-bit immediates, delay slots with an annul bit, and v9's branch-on-register-value (brz, brnz, …) and branch-with-prediction-bit instructions.

## D.10 Seeing what PowerPC’s condition fields make explicit

PowerPC can retain several comparisons in different condition-register fields, rather than treating flags as one undifferentiated value. That can preserve separate decision results; the compiler must track which instruction writes or reads which field. In a two-condition predicate, inspect condition dependencies rather than deducing them from branch count alone.

The 32-bit condition register CR holds eight 4-bit fields cr0–cr7, each with LT, GT, EQ and SO bits; bit numbers are 4n (LT), 4n+1 (GT), 4n+2 (EQ), 4n+3 (SO) for field n. Compares name their destination field; record-form instructions write cr0; CR logical instructions (crand, cror, crxor, …) combine individual bits, so compound conditions need only one branch. Two special registers support control flow: the **link register** LR (return address, written by `bl`) and the **count register** CTR, which `bdnz` decrements and tests in one branch, giving a zero-overhead counted loop. Other Power specials: update-form loads and stores, indexed addressing, `rlwinm` (rotate left, then AND with a mask given by two bit positions) which replaces many shift/mask pairs, and fused floating-point multiply-add.

**Worked: `if (a < b && c == d) goto T` with a, b, c, d in r3–r6.**

```asm
        cmpw   cr0, r3, r4       # cr0.LT = (a < b)
        cmpw   cr1, r5, r6       # cr1.EQ = (c == d)
        crand  0, 0, 6           # CR bit 0 (cr0.LT) = cr0.LT AND CR bit 6 (cr1.EQ)
        blt    cr0, T            # branch on CR bit 0
```

One branch instead of two, and the two compares are independent (different fields), so they can execute in parallel. A counted loop of 100 iterations would set CTR = 100 with `mtctr` and end each iteration with `bdnz loop`.

## D.11 Looking at PA-RISC 2.0 through operand and control choices

PA-RISC is a useful comparison for ISA support for controlling which subsequent work takes effect and for operations that move or transform packed data. Treat a documented mechanism as a semantic choice, not a speed claim. Benchmark under the exact revision and compiled sequence; a feature's historical name does not identify all its uses.

The distinctive mechanism is **nullification**: many arithmetic and compare instructions carry a condition, and if the condition is true the *next* instruction is nullified (fetched but has no effect). Short if-then sequences then need no branch, a form of predication limited to one instruction. Branches have delay slots whose instruction can likewise be nullified depending on direction. PA-RISC also has compare-and-branch and add-and-branch instructions, bit-field extract and deposit, and the MAX packed-halfword multimedia instructions mentioned in D.4.

## D.12 Distinguishing classic ARM from later ARM encodings

Classic 32-bit ARM designs illustrate conditionally executed instructions and instruction forms that combine shifts with arithmetic. Some short branchy patterns turn into predicated operations; unnecessary predication can still consume instruction resources. Do not generalize to every architecture carrying the Arm name, particularly across execution states and generations.

ARMv7 (A32) specifics:

- **Conditional execution**: the top 4 bits of nearly every instruction name a condition (EQ, NE, LT, … or AL = always). A false condition turns the instruction into a no-op. Absolute value: `cmp r0, #0` then `rsblt r0, r0, #0` (reverse subtract: r0 = 0 − r0 only if r0 was negative).
- **Flexible second operand**: an operand can be an immediate (8 bits rotated) or a register shifted by a constant or by another register, in the same instruction: `add r0, r1, r2, lsl #2` computes r1 + 4·r2 (array indexing in one instruction).
- **PC is r15**: reading it gives the instruction's address + 8; writing it is a branch. `ldm sp!, {r4-r6, pc}` restores registers and returns in one instruction.
- **Load/store multiple** (LDM/STM) with a 16-bit register list, plus pre/post-indexed addressing with write-back.
- **Mode switching**: `bx` to an address with bit 0 set enters Thumb state.

These features save instructions in small, in-order cores but complicate high-performance ones: an instruction that conditionally writes a register still needs the old value, and the PC as a general register makes any instruction a potential branch. That motivates the AArch64 redesign below.

## D.13 Trading encoding space for Thumb code density

Thumb uses compact encodings for frequently used operations. Fewer available encoding bits can restrict operand choices or immediates; later profiles add mixed-width encodings. If an illustrative hot loop fits six 16-bit instructions, it takes 12 bytes rather than 24 for six 32-bit instructions, assuming it needs no extra operations.

Original Thumb's 16-bit instructions mostly use only r0–r7 (3-bit fields), two-operand form (destination = one source), small immediates, and no conditional execution except branches. Thumb-2 mixes 16- and 32-bit instructions to regain almost all A32 functionality, and adds an IT ("if-then") instruction that makes up to four following instructions conditional. RISC-V's C extension follows the same recipe: each 16-bit instruction is an exact shorthand for one 32-bit RV instruction (often limited to x8–x15 and small immediates), and 16- and 32-bit instructions mix freely without a mode switch, as the 18-byte loop in D.3 showed.

## ARMv8 (AArch64): what changed from classic ARM

AArch64 is a separate execution state with a new encoding, closer in spirit to MIPS and RISC-V than to ARMv7:

| ARMv7 (A32) | AArch64 (A64) | Reason for change |
|---|---|---|
| 16 registers, PC is r15 | 31 general registers; PC not directly writable; register 31 = zero register or SP depending on the instruction | more registers for compilers; no "any instruction can branch" |
| almost every instruction conditional | only branches, plus conditional select/compare: CSEL, CSINC, CSINV, CSNEG, CCMP | predication complicates out-of-order execution; selects cover the useful cases |
| LDM/STM register lists | LDP/STP (pairs) | multi-register loads are hard to pipeline and to restart after faults |
| 8-bit rotated immediates | 12-bit arithmetic immediates (optionally shifted 12), bitmask logical immediates, MOVZ/MOVK/MOVN | more useful constants |
| no zero-test branch | CBZ/CBNZ (register zero?), TBZ/TBNZ (test one bit) | common tests without touching flags |
| flags set with S suffix | same NZCV model (ADDS, SUBS, CMP = SUBS to zero register) | kept |
| Thumb for density | no compact encoding in AArch64 | simpler decode; density sacrificed |
| integer divide optional | SDIV/UDIV always present | |

The AArch64 and RISC-V designs converge on: 31–32 registers with a zero register, fixed 32-bit instructions, no predication, register + scaled offset addressing, PC-relative address formation (ADRP vs AUIPC). They still differ on flags (AArch64 keeps NZCV) and on addressing richness (AArch64 keeps indexed, pre/post-index and pair addressing).

## D.14 Reading SuperH as an embedded design choice

SuperH's compact fixed-width instruction tradition illustrates density as an engineering priority. A small encoding can reduce instruction fetch traffic while placing pressure on register fields and larger immediate values. Compare the complete compiled loop and any literal loads, not only the byte count of its short arithmetic operations.

SuperH uses only 16-bit instructions with 16 general registers (4-bit fields) and two-operand form. Immediates are just 8 bits, so larger constants come from PC-relative loads of literals stored near the code. Comparisons set a single **T bit**, and branches test T (branch-if-true / branch-if-false, with delayed variants). A multiply-accumulate instruction serves DSP-like code.

## D.15 Interpreting M32R's short and long encodings

M32R includes both short and long instruction forms. Dense encodings and opportunities for parallel issue interact with constraints such as combinations of eligible operations and alignment. A code image with more short operations is not automatically faster; compare fetch grouping and data dependencies with a defined implementation.

M32R mixes 16-bit and 32-bit instructions, with 32-bit instructions aligned on 32-bit boundaries; two 16-bit instructions share a 32-bit word, and some implementations can execute such a pair together. Like SuperH it uses a single condition bit for compares. The design point: density plus a cheap way to get two operations per fetch.

## D.16 Using MIPS-16 as a compact alternative

MIPS-16 provides a dense encoding option with different operand and immediate tradeoffs from ordinary MIPS instructions. Ensure tooling, callable interfaces and mode transitions agree when combining code forms. A memory-constrained program may benefit from smaller code even if uncommon operations need longer sequences.

MIPS16 instructions are 16 bits, use 3-bit register fields (8 registers in most instructions) and short immediates; an EXTEND prefix widens an immediate when needed. The processor switches between MIPS16 and normal MIPS code through jumps (jalx, or a jump-register to an address with bit 0 set), much as ARM switches to Thumb, so every call between the two kinds of code must use the right jump. Contrast RISC-V C, which needs no mode at all.

## Common mistakes and cheat sheet

### Exam traps

- **Branch base address**: RISC-V, AArch64, Power and SPARC are relative to the branch itself, MIPS to branch + 4, ARMv7 to branch + 8.
- **Scaled offsets**: AArch64's unsigned load offset field is scaled by the access size; RISC-V, MIPS, Power and SPARC displacements are plain bytes; RISC-V branch offsets count 2-byte units, MIPS/ARM/Power/SPARC branch offsets count 4-byte words.
- **RISC-V lui/addi**: add 1 to the upper 20 bits whenever bit 11 of the constant is 1, because addi sign-extends. MIPS ori zero-extends, so no correction.
- **ARM carry after subtract** means "no borrow": C = 1 when a ≥ b unsigned (opposite of x86's borrow flag).
- **Signed less-than from flags** is N ≠ V, not just N.
- **Delay slots** (MIPS before R6, SPARC): the instruction after a branch executes regardless (unless annulled), including after jr/ret.
- **Register 31 in AArch64** is the zero register in most data instructions but SP in address and add-immediate forms; x0 in RISC-V is always zero, but r0 in Power is zero only as a base or addi source.
- **Code size vs speed**: fewer bytes or fewer instructions is not, by itself, faster execution.
- **"RISC-V has no conditional move"** is true of the 2017 base ISA; later ratified extensions (Zicond, Zbb) add select-like and bit-manipulation instructions.

### Cheat sheet

| | RISC-V | MIPS | ARMv7 | AArch64 | Power | SPARC |
|---|---|---|---|---|---|---|
| Registers | 32, x0 = 0 | 32, $0 = 0 | 16, PC = r15 | 31 + ZR/SP | 32 | 8 global + 24 windowed |
| ALU immediate | 12 signed | 16 | 8 rotated | 12 (<<12), bitmask | 16 | 13 signed |
| Load/store modes | R + imm | R + imm | R + imm, R + shifted R, pre/post, LDM/STM, literal | R + scaled imm, R + R, pre/post, pair, literal | R + imm, R + R, update | R + imm, R + R |
| Decisions | compare-and-branch | beq/bne, slt | NZCV, conditional execution | NZCV, CSEL, CBZ/TBZ | CR fields | icc/xcc |
| Delay slot | no | yes (before R6) | no | no | no | yes, annul bit |
| Conditional branch reach | ±4 KiB | ±128 KiB | ±32 MiB | ±1 MiB | ±32 KiB | ±8 MiB |
| Distinctive | auipc, C extension, x0 | HI/LO, lwl/lwr, delay slots | conditional execution, LDM/STM, shifted operand | CSEL, LDP/STP, TBZ, MOVK, bitmask immediates | CTR + bdnz, rlwinm, crand, update loads | register windows, annul bit, tagged add |

## D.17 Worked check on weighing density against work

One original loop uses eight 32-bit instructions; a compact alternative uses eleven 16-bit instructions and no extra loads. Compare bytes, then say what cannot be inferred.

**Answer:** The original takes 32 bytes and the alternative 22, a saving of 10 bytes or 31.25%. Dynamic instruction count rises from eight to eleven, so speed depends on fetch and execution behavior. Check cache fit, dependency timing and actual instruction mix before claiming a speedup.

### Practice problems

**P1 (recall).** List the four styles of conditional decision and give one ISA for each.

**Solution.** Compare-and-branch on two registers (RISC-V; MIPS for equality); set-on-compare into a register then branch on it (MIPS slt, Alpha cmplt, RISC-V slt); one set of condition codes written by compares or flag-setting instructions (ARMv7, AArch64, SPARC, x86); multiple condition fields chosen by the compare (Power's eight CR fields).

**P2 (effective addresses).** x0 = 0x4000, x1 = 5. Give the address accessed and any register change for AArch64 (a) `ldr x2, [x0, #40]`, (b) `ldr x2, [x0, x1, lsl #3]`, (c) `ldr x2, [x0, #-8]!`, (d) `ldr x2, [x0], #16`. What does the offset field of (a) contain?

**Solution.** (a) 0x4000 + 40 = 0x4028; the unsigned 12-bit field holds 40 / 8 = 5 because 8-byte loads scale by 8. (b) 0x4000 + 5·8 = 0x4028. (c) Pre-index: address 0x4000 − 8 = 0x3FF8, then x0 = 0x3FF8. (d) Post-index: address 0x4000, then x0 = 0x4010.

**P3 (constants).** Write RISC-V and AArch64 sequences that put 0x0001F800 in a register.

**Solution.** RISC-V: the low 12 bits are 0x800 = 2,048, which as a signed 12-bit value is −2,048, so the upper part must be 0x0001F + 1 = 0x00020: `lui t0, 0x20` gives 0x00020000; `addi t0, t0, -2048` gives 0x00020000 − 0x800 = 0x0001F800 ✓. AArch64: `movz w0, #0xF800` then `movk w0, #0x1, lsl #16` gives 0x0001F800. (A single `mov w0, #0x1F800` is also accepted, because 0x1F800 is a single run of six 1s and therefore a valid bitmask immediate.)

**P4 (branch range).** A RISC-V beq at address 0x0001_0000 must reach a label at 0x0001_2000. Is that possible in one instruction? What do MIPS and AArch64 offer?

**Solution.** The distance is 0x2000 = 8,192 bytes, beyond the RISC-V conditional-branch limit of +4,094. The assembler must invert the condition and branch over a `jal x0, label` (reach ±1 MiB): `bne a0, a1, skip; jal x0, label; skip:`. MIPS beq reaches ±128 KiB, so one instruction suffices (offset field = (0x12000 − 0x10004) / 4 = 2,047). AArch64 B.cond reaches ±1 MiB, so `cmp` + `b.eq` suffices.

**P5 (condition codes).** After ARM `cmp r0, r1` with r0 = 0x7FFFFFFF and r1 = 0xFFFFFFFF, give N, Z, C, V and say whether LT and LO are true.

**Solution.** r0 − r1 = 0x7FFFFFFF − 0xFFFFFFFF = 0x7FFFFFFF + 1 (since −0xFFFFFFFF ≡ 1 mod 2³²) = 0x80000000. N = 1, Z = 0. Unsigned, 0x7FFFFFFF < 0xFFFFFFFF, so a borrow occurs: C = 0. Signed, (2³¹ − 1) − (−1) = 2³¹ does not fit: V = 1. LT = (N ≠ V) = (1 ≠ 1) = false, correct because 2³¹ − 1 > −1. LO = (C = 0) = true, correct because 0x7FFFFFFF < 0xFFFFFFFF unsigned. Using N alone would have wrongly said "less".

**P6 (translation).** Translate the C statement `if (a == 0) b = c; else b = d;` (a, b, c, d in a0–a3 / w0–w3) into RISC-V RV32I and into AArch64 without a branch in the AArch64 version.

**Solution.** RISC-V:

```asm
        bne   a0, x0, else
        mv    a1, a2           # b = c
        j     end
else:   mv    a1, a3           # b = d
end:
```

AArch64:

```asm
        cmp   w0, #0
        csel  w1, w2, w3, eq   // b = (a == 0) ? c : d
```

RISC-V executes 3 instructions when a == 0 (bne not taken, mv, j) and 2 otherwise (bne taken, mv), and the branch can mispredict; AArch64 always executes 2 and has no branch to mispredict.

**P7 (multi-step: density and dynamic count).** Rewrite the RISC-V array-sum loop of D.3 so the loop body has only four instructions by comparing the pointer with an end pointer. Give the static size and dynamic count, and compare with AArch64's 4n + 4.

**Solution.**

```asm
sum2:   li    a2, 0
        slli  a1, a1, 2        # n * 4 bytes
        add   a1, a0, a1       # a1 = end = a + 4n
        beq   a0, a1, done     # empty array
loop:   lw    a3, 0(a0)
        add   a2, a2, a3
        addi  a0, a0, 4
        bne   a0, a1, loop     # compare two registers: no flags, no counter
done:   mv    a0, a2
        ret
```

Static: 10 instructions = 40 bytes uncompressed. Dynamic: 4 before the loop + 4n + 2 after = 4n + 6, so 22 for n = 4 (checked on a model for n = 0…6). Now both ISAs need 4 instructions per element. RISC-V needs no counter, because its two-register bne compares the pointer with the end pointer (doing the work of AArch64's subs + b.ne pair), while its separate addi does what AArch64's post-index load does for free.

**P8 (judgement).** A designer argues: "Register windows make SPARC calls free, so SPARC will always beat RISC-V on recursive code." Evaluate.

**Solution.** Windows avoid saving and restoring registers only while the call depth stays within the physical windows. Deep recursion overflows them, and each overflow trap spills 16 registers to memory, plus a trap's overhead, possibly more than a RISC-V callee that saves only the registers it actually uses. Context switches must save every live window. Delay slots, clock rate, CPI and compiler quality matter too. The claim confuses an ISA feature with whole-program performance; measure execution time on the workload.

[Exact-edition contents](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) · [Publisher companion](https://shop.elsevier.com/books/book-companion/9780128122754)
