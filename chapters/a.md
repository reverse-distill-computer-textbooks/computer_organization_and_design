# A · The Basics of Logic Design

## Learning outcomes

After this appendix you should be able to:

- Move between a truth table, a Boolean equation and a gate circuit; simplify with Boolean algebra, De Morgan's laws and Karnaugh maps (including don't-cares).
- Build and explain decoders, multiplexers, PLAs and ROMs, and size a ROM or PLA for a given function.
- Design a 1-bit ALU cell and chain it into a 32-bit ALU that does AND, OR, add, subtract, NOR and set-less-than, with zero detection and signed-overflow detection.
- Derive carry-lookahead equations from generate/propagate signals and count gate delays for ripple, 4-bit and 16-bit lookahead adders.
- Explain latches, edge-triggered flip-flops, register files, SRAM and DRAM, and design a small Moore or Mealy finite-state machine from a word description.
- Check a path for setup and hold, including clock skew, and say how an FPGA realises logic with lookup tables.

**Notation used throughout.** A' means NOT A, A·B (or AB) means AND, A + B means OR, A ⊕ B means XOR. In a truth table the row number written in binary is the input pattern, so for inputs A, B, C the row "m5" is A=1, B=0, C=1.

## A.1 Turning an instruction into a circuit

Treat a datapath as a collection of combinational functions connected by state elements. The combinational part computes candidates from current inputs; the storage elements define when a new value becomes architecturally visible. Use that separation when diagnosing a mismatch: a correct value appearing one cycle late points to a different bug from an incorrect value computed on the intended cycle.

Two kinds of logic block:

| Kind | Output depends on | Has memory? | Examples |
|---|---|---|---|
| Combinational | present inputs only | no | gates, adder, ALU, multiplexer, decoder, ROM read |
| Sequential | present inputs **and** stored state | yes | latch, flip-flop, register, register file write, FSM |

Signals are binary: a wire is *asserted* (logically true) or *deasserted*. Whether "asserted" means high or low voltage is a convention; this note uses active-high. Chapter 4's single-cycle datapath is exactly this picture: one big combinational network (instruction memory read, register read, immediate generator, ALU, data memory read, multiplexers) between state elements (PC, register file, data memory) that update on a clock edge.

## A.2 Three forms of the same Boolean function

Logic equations express dependencies compactly, truth tables specify every input case, and gates expose an implementation. For example, the two-input exclusive-or is 1 exactly when the inputs differ. Use a truth table as a small exhaustive test oracle, then use equations or a gate diagram to understand how the implementation computes it. A different equation may describe an equivalent circuit.

### Gates and truth tables

| A B | AND | OR | NAND | NOR | XOR | XNOR |
|---|---|---|---|---|---|---|
| 0 0 | 0 | 0 | 1 | 1 | 0 | 1 |
| 0 1 | 0 | 1 | 1 | 0 | 1 | 0 |
| 1 0 | 0 | 1 | 1 | 0 | 1 | 0 |
| 1 1 | 1 | 1 | 0 | 0 | 0 | 1 |

A function of n inputs has a truth table with 2ⁿ rows, and there are 2^(2ⁿ) distinct functions of n inputs (16 for n = 2). NAND alone, or NOR alone, is *universal*: NOT A = A NAND A; A·B = (A NAND B) NAND (A NAND B); A + B = A' NAND B'.

### Boolean algebra laws

```text
Identity      A + 0 = A          A · 1 = A
Zero/one      A + 1 = 1          A · 0 = 0
Inverse       A + A' = 1         A · A' = 0
Idempotent    A + A = A          A · A = A
Commutative   A + B = B + A      A · B = B · A
Associative   A + (B + C) = (A + B) + C,   same for ·
Distributive  A · (B + C) = A·B + A·C
              A + (B · C) = (A + B) · (A + C)     <- no counterpart in ordinary algebra
Absorption    A + A·B = A        A · (A + B) = A
Combining     A·B + A·B' = A
Useful        A + A'·B = A + B
De Morgan     (A + B)' = A' · B'     (A · B)' = A' + B'
```

**Why De Morgan holds.** (A + B)' is 1 only in the single row where A = 0 and B = 0, which is exactly where A'·B' is 1. Generalised: complement a whole expression by swapping + with ·, swapping 0 with 1, and complementing every variable: (A·B + C)' = (A' + B')·C'.

**Proof of the second distributive law** (exam favourite): (A + B)(A + C) = A + AC + AB + BC = A(1 + C + B) + BC = A + BC.

### Canonical forms

- **Sum of products (SOP)**: OR together one AND term (a *minterm*) for every row where the output is 1. Written F = Σm(…).
- **Product of sums (POS)**: AND together one OR term (a *maxterm*) for every row where the output is 0. Written F = ΠM(…). The maxterm for row A=1, B=0, C=0 is (A' + B + C): each literal is chosen so the term is 0 on that row.

SOP maps directly to two levels of logic: AND gates feeding one OR gate (or NAND–NAND, by De Morgan). That is what a PLA implements.

### Karnaugh maps

A K-map lays out the truth table so that adjacent cells differ in exactly one variable (rows and columns use Gray-code order 00, 01, 11, 10, and the map wraps around at its edges). Grouping a rectangle of 1, 2, 4 or 8 adjacent 1s applies the combining law A·X + A'·X = X repeatedly: a group of 2ᵏ cells eliminates k variables.

Procedure:
1. Fill the map from the truth table (put X in don't-care cells).
2. Cover every 1 with the fewest, largest power-of-two rectangles; groups may overlap and may wrap around edges and corners. A don't-care may be included in a group if it makes the group larger; it never has to be covered.
3. For each group, keep only the variables that are constant across the group (unprimed if constant 1, primed if constant 0).
4. OR the group terms.

**Worked example 1 (3 variables).** F(A,B,C) = Σm(0, 2, 3, 6, 7).

```text
            BC=00  01  11  10
   A=0        1    0   1   1
   A=1        0    0   1   1
```

The four cells with B = 1 (columns 11 and 10, both rows) form a group of 4: term **B**. Cell m0 (A=0, B=0, C=0) is still uncovered; it is adjacent to m2 (A=0, BC=10) by wrap-around, giving the pair m0, m2 where A = 0 and C = 0: term **A'C'**. So F = B + A'C'. Check row m4 (A=1, B=0, C=0): B = 0 and A'C' = 0, so F = 0, matching the table. The POS form from the 0 cells (m1, m4, m5) groups m1, m5 (B=0, C=1 → maxterm B + C') and m4, m5 (A=1, B=0 → A' + B), giving F = (A' + B)(B + C'); multiplying out gives B + A'C' again.

**Worked example 2 (4 variables, corners).** F(A,B,C,D) = Σm(0, 1, 2, 5, 8, 9, 10).

```text
             CD=00  01  11  10
   AB=00       1    1   0   1
   AB=01       0    1   0   0
   AB=11       0    0   0   0
   AB=10       1    1   0   1
```

- The four corners m0, m2, m8, m10 are mutually adjacent through wrap-around: B = 0, D = 0 everywhere → **B'D'**.
- m0, m1, m8, m9 (rows 00 and 10, columns 00 and 01): B = 0, C = 0 → **B'C'**.
- m5 (0101) remains; pair it with m1 (0001): A = 0, C = 0, D = 1 → **A'C'D**.

F = B'D' + B'C' + A'C'D. (Checked against all 16 rows of the truth table.)

**Worked example 3 (don't-cares).** Output 1 when a BCD digit ABCD (A is the most significant bit) is 5 or more. Inputs 10–15 never occur, so they are don't-cares: F = Σm(5,6,7,8,9) + d(10,…,15). Using the X cells: the whole A = 1 half of the map (m8–m15) is 1s and Xs → **A**; m5, m7, m13, m15 → **BD**; m6, m7, m14, m15 → **BC**. F = A + BD + BC, three terms instead of the five minterms you would need without don't-cares.

## A.3 Data selection and decoding without storage

A multiplexer chooses one of several data values; a decoder turns an encoded selector into individual enable signals. Both are combinational. Use a multiplexer for a datapath choice and a decoder when distinct consumers need named enables. In a two-input multiplexer with select s, the output is (not s AND d0) OR (s AND d1). No previous output is required.

### Decoders

An n-to-2ⁿ decoder has n inputs and 2ⁿ outputs; exactly one output (the one whose index equals the input value) is asserted. Output k is simply minterm k, so a 3-to-8 decoder computes Out5 = I2·I1'·I0. An enable input forces all outputs low when deasserted. An *encoder* does the reverse (2ⁿ inputs, n outputs); a *priority encoder* reports the highest-numbered asserted input. Uses: register-file write select, memory row select, opcode decoding.

### Multiplexers

A 2ⁿ-to-1 multiplexer has 2ⁿ data inputs and n select lines. As an equation, a 4-to-1 mux is

```text
Out = S1'S0'·D0 + S1'S0·D1 + S1S0'·D2 + S1S0·D3
```

i.e. a decoder on the selects, ANDed with the data, ORed together. A mux for 32-bit buses is 32 copies of a 1-bit mux sharing the select lines. A 2ⁿ-to-1 mux can realise *any* function of n variables: wire the truth-table outputs to the data inputs and the variables to the selects. (Shannon expansion F = x'·F(x=0) + x·F(x=1) generalises this.)

### Two-level logic and PLAs

A **programmable logic array (PLA)** implements a set of SOP functions: an AND plane forms product terms from the inputs and their complements, then an OR plane sums chosen terms into each output. A product term used by several outputs is built only once. PLA cost is usually estimated as

```text
PLA size ≈ (number of inputs + number of outputs) × number of distinct product terms
```

**Example: full adder in a PLA.** Inputs a, b, cin; outputs Sum and Cout.

```text
Sum  = a'b'cin + a'b cin' + a b'cin' + a b cin      (4 minterms; XOR cannot be simplified in SOP)
Cout = a b + a cin + b cin                           (3 terms after K-map minimisation)
```

The two outputs share no term in this minimised form, so the PLA needs 7 product terms: size ≈ (3 + 2) × 7 = 35 crosspoints. If instead Cout used its unminimised minterms m3, m5, m6, m7, it could share m7 (a b cin) with Sum: 4 + 3 = 7 distinct terms anyway, so here minimisation does not shrink the PLA.

### ROMs

A **read-only memory** with n address lines and m-bit words stores the complete truth table: 2ⁿ × m bits. The address decoder is a full decoder (all 2ⁿ minterms), so a ROM never benefits from don't-cares or shared terms, but it is regular and easy to change. The full adder as a ROM is 2³ × 2 = 16 bits. Rule of thumb: ROM size grows exponentially with the number of inputs; PLA size grows with the number of product terms actually needed. That trade-off returns in [Appendix C](c.md) when control units are sized.

### Don't-cares

Two kinds appear: **output don't-cares** (for some input combination we do not care what the output is, e.g. MemtoReg for a store) and **input don't-cares** (for some output the value of an input is irrelevant, written X in an input column to compress rows). Both give a minimiser freedom; a ROM cannot exploit either.

### Arrays of logic elements

Datapaths operate on buses: a 32-bit AND is 32 AND gates side by side; a 32-bit 2-to-1 mux is 32 one-bit muxes with a common select. Drawings show a bus as one thick line with a width label.

## A.4 Describing concurrent behavior

Hardware descriptions specify behavior that exists concurrently. A SystemVerilog continuous assignment models continuously computed logic; an edge-triggered procedural block can describe a register. Use defaults or cover every branch in combinational blocks to avoid inferring state unintentionally. For clocked state updates, nonblocking assignment makes the intended evaluation of old values explicit in the usual synchronous coding style.

The book uses Verilog. Three constructs carry most of the weight:

```verilog
// 1. Continuous assignment: pure combinational logic
module mux2 #(parameter W = 32) (input [W-1:0] d0, d1, input s, output [W-1:0] y);
  assign y = s ? d1 : d0;
endmodule

// 2. Combinational always block: every output assigned on every path
module alu_core (input [3:0] ctl, input [31:0] a, b, output reg [31:0] y);
  always @(*) begin
    case (ctl)
      4'b0000: y = a & b;
      4'b0001: y = a | b;
      4'b0010: y = a + b;
      4'b0110: y = a - b;
      4'b0111: y = ($signed(a) < $signed(b)) ? 32'd1 : 32'd0;
      4'b1100: y = ~(a | b);
      default: y = 32'd0;        // without a default, a latch would be inferred
    endcase
  end
endmodule

// 3. Clocked always block: a register with enable (nonblocking <=)
module reg_en #(parameter W = 32) (input clk, en, input [W-1:0] d, output reg [W-1:0] q);
  always @(posedge clk) if (en) q <= d;
endmodule
```

Key semantics: a `wire` is driven continuously; a `reg` is a variable assigned inside `always` (it is *not* necessarily a hardware register). Blocking `=` updates immediately within the block (use it for combinational logic); nonblocking `<=` schedules the update for the end of the time step, so all registers sample old values together (use it for clocked logic).

## A.5 Building one unit for several operations

An ALU can share operands and use an operation selector to choose among candidate results. Two's-complement subtraction reuses addition by complementing the second operand and setting the incoming carry to 1. Use separate predicates for carry-out and signed overflow: adding 7 and 1 in four bits yields 1000 with no carry-out, yet the signed result overflows.

### The 1-bit ALU cell

Build it in stages:

1. **AND and OR**: two gates and a mux selected by Operation.
2. **Add**: a full adder (Sum = a ⊕ b ⊕ CarryIn, CarryOut = ab + a·CarryIn + b·CarryIn) becomes the third mux input.
3. **Subtract**: a − b = a + b' + 1. Add a *Binvert* mux that feeds b' instead of b, and set CarryIn of bit 0 to 1. Since both always happen together, one signal **Bnegate** drives Binvert in every cell and CarryIn of bit 0.
4. **NOR**: add an *Ainvert* mux. With Ainvert = Bnegate = 1, the AND path gives a'·b' = (a + b)' by De Morgan.
5. **Set-less-than**: add a fourth mux input, *Less*. In bits 1–31 Less is wired to 0. In bit 0 it comes from the **Set** output of bit 31.

```text
   Ainvert        Binvert                         Operation (2 bits)
      |              |                                 |
 a -[mux a/a']--+----------------------[AND]------> 0 |
                |  b -[mux b/b']--+----[OR ]------> 1 |--> Result_i
                +-----------------+----[ADD]------> 2 |
                                  |      ^   |
                                  |  CarryIn CarryOut
                                Less ------------> 3 |
```

### ALU control lines

| Ainvert | Bnegate | Operation | Function |
|---|---|---|---|
| 0 | 0 | 00 | AND |
| 0 | 0 | 01 | OR |
| 0 | 0 | 10 | add |
| 0 | 1 | 10 | subtract |
| 0 | 1 | 11 | set less than |
| 1 | 1 | 00 | NOR |

Read as a 4-bit code Ainvert·Bnegate·Op1·Op0 these are 0000, 0001, 0010, 0110, 0111, 1100, the encoding [Chapter 4](04.md) and [Appendix C](c.md) use.

### The 32-bit ALU

Chain 32 cells, CarryOut of bit i to CarryIn of bit i+1 (a *ripple-carry* adder). The most significant cell is special:

- **Overflow** = CarryIn₃₁ ⊕ CarryOut₃₁. Why: signed overflow happens only when both operands (after the Binvert) have the same sign and the result's sign differs. If both sign bits are 0, the result sign is 1 only when a carry enters bit 31 and none leaves; if both are 1, a carry always leaves, and the result sign is 0 only when no carry entered. If the signs differ, carry-in and carry-out of bit 31 are equal and overflow is impossible. Equivalently: overflow on add = a₃₁b₃₁s₃₁' + a₃₁'b₃₁'s₃₁.
- **Set** = the adder's sum bit in bit 31 during a subtract, i.e. the sign of a − b. It is routed to Less of bit 0, so slt produces 0…01 or 0…00.
- **Corrected slt.** The sign of a − b is wrong when the subtraction overflows. The robust rule is **Set = Sum₃₁ ⊕ Overflow**. In 4 bits, 7 < −8 is false, but 0111 − 1000 = 1111 (overflow), whose sign bit wrongly says "less". With the XOR the answer is correct. A brute-force check of all 256 4-bit pairs finds 64 wrong answers for the naive version and none for the corrected one.
- **Zero** = (Result₃₁ + … + Result₀)', one 32-input NOR. Used by beq: subtract, then test Zero.

Unsigned comparison (sltu, bltu) uses the carry out instead: for a − b computed as a + b' + 1, CarryOut₃₁ = 1 exactly when a ≥ b as unsigned numbers.

## A.6 Computing carries in groups

For bit i, generate g = a AND b and propagate p = a XOR b give carry-out g OR (p AND carry-in). Expanding the recurrence avoids waiting for every previous bit serially; groups and trees control fan-in and wiring cost. Consider grouping when addition limits the clock period. For low-speed, area-limited work, a simple ripple structure may suffice.

### Why ripple carry is slow

Each carry needs two gate levels (AND then OR) after the previous one, so an n-bit ripple adder's carry chain is about 2n gate delays: 32 for 16 bits, 64 for 32 bits.

### Generate and propagate

Rewrite cᵢ₊₁ = aᵢbᵢ + (aᵢ + bᵢ)cᵢ = gᵢ + pᵢcᵢ with

```text
gi = ai · bi        bit i creates a carry regardless of ci
pi = ai + bi        bit i passes an incoming carry along
```

(The OR form of pᵢ is the one usually drawn for this design; the XOR form aᵢ ⊕ bᵢ above in the framing paragraph also works, because the case aᵢ = bᵢ = 1 is already covered by gᵢ, and the XOR can be reused for the sum. Both versions were checked exhaustively.) Substituting repeatedly:

```text
c1 = g0 + p0c0
c2 = g1 + p1g0 + p1p0c0
c3 = g2 + p2g1 + p2p1g0 + p2p1p0c0
c4 = g3 + p3g2 + p3p2g1 + p3p2p1g0 + p3p2p1p0c0
```

Each carry is now two levels of logic once the g's and p's are known, but the gates widen with every bit, so full lookahead over 32 bits is impractical. Hence **hierarchy**: treat a 4-bit block as one super-bit with

```text
P0 = p3p2p1p0                              (the block passes a carry through)
G0 = g3 + p3g2 + p3p2g1 + p3p2p1g0         (the block creates a carry out by itself)
```

and similarly P1, G1 for bits 7–4, P2, G2 for bits 11–8, P3, G3 for bits 15–12. A second-level lookahead unit computes the block carries with equations of the same shape:

```text
C1 = G0 + P0c0                                       (carry into bit 4)
C2 = G1 + P1G0 + P1P0c0                              (carry into bit 8)
C3 = G2 + P2G1 + P2P1G0 + P2P1P0c0                   (carry into bit 12)
C4 = G3 + P3G2 + P3P2G1 + P3P2P1G0 + P3P2P1P0c0      (carry out of bit 15)
```

### Worked gate-delay count (each AND or OR = 1 delay)

| Signal | Built from | Ready after |
|---|---|---|
| gᵢ, pᵢ | one AND / OR on aᵢ, bᵢ | 1 |
| Pⱼ | one AND of four pᵢ | 2 |
| Gⱼ | AND then OR of gᵢ, pᵢ | 3 |
| C4 (16-bit carry out) | AND then OR of Gⱼ, Pⱼ | 5 |
| carry out of a single 4-bit CLA | AND then OR of gᵢ, pᵢ | 3 |

So the 16-bit two-level lookahead adder produces its carry out in **5** gate delays versus **32** for ripple carry: 6.4 times faster on that signal. A single 4-bit CLA gives its carry out in 3 delays versus 8 for 4-bit ripple. (Each sum bit needs one more XOR level after its carry arrives.)

### Worked numeric example

a = 0011 1100 0101 1010 (0x3C5A), b = 0101 0110 1110 0111 (0x56E7), c0 = 0.

```text
         bits 15-12  11-8   7-4    3-0
a           0011     1100   0101   1010
b           0101     0110   1110   0111
g = a·b     0001     0100   0100   0010
p = a+b     0111     1110   1111   1111
```

- Block 0 (bits 3–0): all four p = 1 → P0 = 1. g1 = 1 and p3 = p2 = 1 → G0 = p3p2g1 = 1.
- Block 1 (bits 7–4): P1 = 1; g2 = 1 and p3 = 1 → G1 = 1.
- Block 2 (bits 11–8): p0 = 0 → P2 = 0; g2 = 1, p3 = 1 → G2 = 1.
- Block 3 (bits 15–12): p3 = 0 → P3 = 0; g3 = 0 and every other G term contains p3 → G3 = 0.
- C1 = G0 = 1, C2 = G1 + … = 1, C3 = G2 + … = 1, C4 = G3 + P3(…) = 0 + 0 = 0.

Check: 0x3C5A + 0x56E7 = 0x9341, which fits in 16 bits, so there is no carry out (C4 = 0); the carries into bits 4, 8 and 12 are all 1 (for instance the low nibbles 1010 + 0111 = 1 0001 do carry), matching C1–C3.

## A.7 Clock edges organize observation

An edge-triggered design captures state on a clock transition and allows combinational signals to settle between transitions. The period limits time available for computation, while skew changes the actual launch-to-capture separation. Use a common clock and explicit clock enables for elementary designs; consider specialized clock-control cells only with implementation-specific timing and power review.

Vocabulary: the **clock period** (cycle time) is the time for one full cycle; **clock frequency** = 1 / period (250 ps ↔ 4 GHz). The **rising edge** and **falling edge** are the transitions. In an **edge-triggered** methodology all state changes happen on one chosen edge; between edges the combinational logic must settle. A state element can then be read and written in the same cycle without a race: the read sees the old value during the cycle, and the new value is written at the edge.

```text
 state element 1 --> combinational logic --> state element 2
       ^                                          ^
       +----------------- clock ------------------+
 (launch at edge k)   (must settle before edge k+1)   (capture at edge k+1)
```

A **clock enable** (write signal) controls *whether* a state element captures at the next edge; that is the right way to hold a register, rather than gating the clock itself, which adds skew and can glitch.

## A.8 Choosing how to store a bit or a word

A latch responds throughout its enabled interval; a flip-flop captures at an edge. Registers collect bits to store a word or state vector. Edge-triggered storage simplifies many small CPU designs because state updates align to an edge. A latch-based pipeline can intentionally borrow time across a phase boundary, but needs a timing methodology that accounts for transparency.

### SR latch

Two cross-coupled NOR gates. Inputs S (set) and R (reset); outputs Q and Q'. S = 1 forces Q = 1; R = 1 forces Q = 0; S = R = 0 holds the stored value (the feedback keeps it); S = R = 1 is disallowed (both outputs 0, and the state after releasing both at once is unpredictable).

### D latch

Adds gating so the stored bit is D while clock C = 1: S = D·C, R = D'·C. While C = 1 the latch is **transparent** (Q follows D); while C = 0 it holds. Problem for a datapath: if Q feeds back through logic to D during the transparent phase, a value can race round the loop several times in one phase.

### D flip-flop

Two D latches in series, the first (master) enabled when C = 0 and the second (slave) when C = 1. The master tracks D while the clock is low; at the rising edge it closes and the slave opens, passing the captured value to Q. Net effect: Q changes only at the rising edge, to the value D had just before it. Timing parameters:

- **Setup time** t_setup: D must be stable this long *before* the edge.
- **Hold time** t_hold: D must stay stable this long *after* the edge.
- **Clock-to-Q** (propagation) delay t_cq: from the edge until Q shows the new value.

### Register file

A register file of R registers, each W bits, with two read ports and one write port (the arrangement RISC-V needs):

- **Read**: each read port is a W-bit, R-to-1 multiplexer whose select is the 5-bit register number (rs1 or rs2). Reading is combinational.
- **Write**: a 5-to-32 decoder on rd, each output ANDed with RegWrite, drives the enable of one register; the write data goes to every register's D inputs. Writing happens at the clock edge.
- RISC-V x0: hardwire its outputs to 0 and never enable its write.

Size: 32 registers × 32 bits = 1,024 flip-flops for RV32 (2,048 for RV64). If a register is read and written in the same cycle, a purely edge-triggered file returns the *old* value during that cycle; a design that wants the new value (as the Chapter 4 pipeline does for the writeback/decode hazard) writes in the first half of the cycle and reads in the second, or adds an internal bypass.

## A.9 Choosing static or refreshed storage

SRAM holds its value as long as power persists, without periodic refresh; DRAM stores charge that must be refreshed. SRAM is generally suited to small, fast arrays, while DRAM offers greater density for larger memories. Choose based on required latency, capacity, and energy, not merely on the name. Both lose ordinary stored contents without power.

### SRAM

- A cell is a pair of cross-coupled inverters plus access transistors: commonly 6 transistors per bit.
- Interface: address lines, data in/out, Chip select, Output enable, Write enable. *Access time* is the delay from a valid address to valid data out.
- Big arrays are not built as one huge mux. Instead a **two-level decode** is used: the address is split into a row part that drives a row decoder (selecting one *word line*, a whole row of cells) and a column part that drives column multiplexers choosing which bits of that row reach the outputs. Shared output lines are driven through **tri-state buffers** (output 0, 1, or disconnected/high-impedance) so many cells can share one wire.

**Worked organisation.** A 32K × 8 SRAM stores 262,144 bits and needs 15 address bits. Arrange it as a square 512 × 512 cell array: 9 address bits drive a 9-to-512 row decoder; each row holds 512 bits = 64 bytes; the remaining 6 address bits select one of 64 columns for each of the 8 output bits (eight 64-to-1 column muxes). 9 + 6 = 15 address bits, and 512 × 512 = 32K × 8. A flat design would need a 15-to-32,768 decoder, which is far too large.

### DRAM

- A cell is one transistor and one capacitor, so DRAM is several times denser and cheaper per bit than SRAM.
- Reading is destructive and the charge leaks, so every row must be **refreshed** (read and written back) periodically, typically within tens of milliseconds. Refresh is done a row at a time.
- Addresses are sent in two halves: the row address (with RAS, row access strobe) opens a row into a row buffer; the column address (with CAS, column access strobe) then selects bits from it. Further accesses to the open row are fast; this is why DRAM bandwidth depends heavily on locality, and why synchronous DRAMs transfer bursts.

**Worked refresh overhead.** A DRAM with 8,192 rows must refresh each row every 64 ms. Spread evenly, one row refresh is due every 64 ms / 8,192 = 7.8125 µs. If refreshing a row occupies the array for 50 ns, the array is busy refreshing 50 ns / 7,812.5 ns = 0.64% of the time.

**Error detection.** A single parity bit per word detects any odd number of flipped bits but cannot correct; [Chapter 5](05.md) covers Hamming codes that correct single-bit errors and detect double-bit errors (SEC/DED), as used in server memory.

## A.10 Logic with a remembered history

A finite-state machine represents relevant history with a finite state variable. Next-state logic takes current state and inputs; a Moore output depends only on state, whereas a Mealy output also depends on current inputs. Use explicit states when protocol legality depends on previous events, such as a response being permissible only after accepting a request.

### Structure

```text
            +--------------------+
 inputs --->| next-state logic   |---> next state ---> [state register] ---+---> current state
     +----->| (combinational)    |                          ^ clock        |
     |      +--------------------+                                         |
     +---------------------------------------------------------------------+
 current state (and, for Mealy, the inputs) ---> output logic ---> outputs
```

A machine with S states needs ⌈log₂ S⌉ state bits in binary encoding (one-hot encoding uses S flip-flops but simpler logic). Design recipe:

1. Turn the word description into a state diagram; give each state a meaning ("have seen …").
2. Write the state-transition table (current state, input → next state, output).
3. Choose an encoding.
4. Derive next-state and output equations (K-maps), treating unused codes as don't-cares unless safety requires otherwise.
5. Check by tracing an input sequence.

### Worked design: detect the pattern 101 (overlaps allowed)

Input X arrives one bit per clock. Output Z = 1 when the last three inputs were 1, 0, 1.

**Moore version** (output tied to state, so it needs a "found" state):

| State | Meaning | Next if X=0 | Next if X=1 | Z |
|---|---|---|---|---|
| S0 = 00 | nothing useful seen | S0 | S1 | 0 |
| S1 = 01 | last input was 1 | S2 | S1 | 0 |
| S2 = 10 | last inputs 1,0 | S0 | S3 | 0 |
| S3 = 11 | just saw 1,0,1 | S2 | S1 | 1 |

S3 on X = 0 goes to S2 because the final 1 of "101" can start the next "10…": that is the overlap.

With state bits Q1Q0, read the next-state bits off the table:

```text
N1 = 1 for (Q1Q0, X) = (01,0), (10,1), (11,0)   ->  N1 = Q0·X' + Q1·Q0'·X
N0 = 1 exactly when X = 1 (in every state)      ->  N0 = X
Z  = Q1·Q0
```

Check (01,0): Q0X' = 1 → N1 = 1, next = 10 = S2 ✓. Check (11,1): Q0X' = 0 and Q0' = 0 → N1 = 0, next = 01 = S1 ✓.

**Mealy version** (output on the transition; three states suffice):

| State | Next, Z if X=0 | Next, Z if X=1 |
|---|---|---|
| S0 = 00 | S0, 0 | S1, 0 |
| S1 = 01 | S2, 0 | S1, 0 |
| S2 = 10 | S0, 0 | S1, **1** |

Equations: N1 = Q0·X', N0 = X, Z = Q1·X.

**Trace** of input 1 1 0 1 0 1 1 0, one bit per cycle (state shown is the state during that cycle):

| Cycle | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| X | 1 | 1 | 0 | 1 | 0 | 1 | 1 | 0 |
| Moore state | S0 | S1 | S1 | S2 | S3 | S2 | S3 | S1 |
| Moore Z | 0 | 0 | 0 | 0 | 1 | 0 | 1 | 0 |
| Mealy Z | 0 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |

The Mealy machine asserts Z in the *same* cycle as the final 1 (cycles 3 and 5); the Moore machine asserts it one cycle later (4 and 6), when it is in S3. Both designs were checked against direct pattern matching on 2,000 random input strings. Trade-off: Mealy needs fewer states and reacts sooner, but its output can glitch with the input and puts the input-to-output path into the timing of whatever it drives; Moore outputs are stable for the whole cycle.

## A.11 Checking a path against setup and hold

Setup analysis compares the latest arrival with the time data must be stable before capture. Hold analysis checks that the earliest arrival is not too soon after capture. Slowing the clock usually helps a single-cycle setup constraint but does not inherently fix a same-edge hold violation. Check both minimum and maximum path delays and include clock uncertainty.

### The two constraints for an edge-triggered path

```text
Setup (max delays):  T_clock ≥ t_cq,max + t_comb,max + t_setup + t_skew
Hold  (min delays):  t_cq,min + t_comb,min ≥ t_hold + t_skew
```

**Clock skew** is the difference in arrival time of the same clock edge at two state elements. Whether skew helps or hurts setup depends on its sign, so a conservative methodology (the one used here) charges the worst-case magnitude against both checks. The hold inequality has no T_clock in it: launch and capture happen on the *same* edge, so a hold violation cannot be fixed by slowing the clock, only by adding delay to the short path (or reducing skew).

**Worked example.** Flip-flops: t_cq,max = 80 ps, t_cq,min = 40 ps, t_setup = 60 ps, t_hold = 70 ps. Logic: longest path 500 ps, shortest path 20 ps. Skew up to 30 ps.

- Setup: T ≥ 80 + 500 + 60 + 30 = 670 ps, so f_max = 1 / 670 ps ≈ 1.49 GHz.
- Hold: 40 + 20 = 60 ps, but it must be ≥ 70 + 30 = 100 ps. Violated by 40 ps. Insert at least 40 ps of buffer delay on the short path only; the long path (and so the clock period) is unchanged as long as the buffers are not on it.

### Other methodologies and hazards

- **Level-sensitive (latch-based) two-phase clocking** uses two non-overlapping clocks φ1 and φ2; latches on φ1 feed logic that feeds latches on φ2 and back. Because one of the two latches in any loop is always closed, no signal can race all the way round, and logic can *borrow time* across the phase boundary.
- **Asynchronous inputs** (a button, a signal from another clock domain) can change at any moment and may violate setup or hold, leaving a flip-flop **metastable** (output between 0 and 1 for an unbounded time). A **synchronizer**, two flip-flops in series, gives the first one a whole cycle to resolve; this makes failure very unlikely but never impossible.

## A.12 Configurable logic versus fixed silicon

An FPGA implements adaptable circuits using configured lookup tables, routing, and dedicated hardware resources. Use it for prototyping and changing requirements; a fixed ASIC can justify greater engineering expense for better area, energy, or volume economics. A k-input LUT directly represents a Boolean function of up to k inputs and holds 2^k configuration bits in that idealized model.

Field-programmable devices, from simplest to richest:

- **PLD / PAL / PLA**: programmable two-level AND–OR arrays (the PLA of A.3, made field-programmable).
- **CPLD**: several PLA-like blocks joined by programmable interconnect.
- **FPGA**: a grid of configurable logic blocks (each holding small LUTs, flip-flops and carry logic) plus programmable routing, with hard blocks such as RAM, multiply–accumulate units and clock managers. The configuration is usually held in SRAM cells and loaded at power-up.

A LUT *is* a tiny ROM: a k-input LUT is a 2ᵏ × 1 memory whose address lines are the inputs. **Worked sizing.** Implement an arbitrary 6-input function with 4-input LUTs: split on two inputs e, f (Shannon expansion) into four 4-input cofactors (4 LUTs), then select among them with a 4-to-1 mux. That mux has 6 inputs, too many for one 4-LUT, so build it from three 2-to-1 muxes (each a 3-input function, one LUT each). Total 7 LUTs = 112 configuration bits and 3 LUT levels, compared with one 6-input LUT of 64 bits and 1 level.

## A.13 Bringing logic, state, and timing together

A design needs three kinds of evidence: correct data transformations, correct state changes across cycles, and physical timing that makes those changes reliable. Use exhaustive input checking for very small functions, temporal assertions for protocol state, and implementation timing reports to evaluate the realized paths. No one of those validates the other two.

### Common mistakes and exam traps

- **Carry-out is not overflow.** Unsigned overflow is the carry out of the MSB; signed overflow is carry-in ⊕ carry-out of the MSB. 7 + 1 in 4 bits overflows signed with no carry; 1111 + 1111 (−1 + −1) carries out yet is a correct signed −2.
- **slt from the sign bit alone** is wrong whenever the subtraction overflows; use Sum₃₁ ⊕ Overflow.
- **K-map ordering** must be Gray code (00, 01, 11, 10), not binary; forgetting wrap-around misses edge and corner groups. Group sizes must be powers of two; an L-shape of three cells is two overlapping pairs, not one group.
- **Don't-cares are optional**: include one only if it enlarges a group.
- **De Morgan**: complement every literal *and* swap AND with OR. (A·B)' is A' + B', not A'·B'.
- **ROM vs PLA**: a ROM is 2ⁿ × m bits whatever the function; a PLA's size depends on the distinct product terms.
- **Latch vs flip-flop**: a D latch is transparent for the whole enabled level; only a flip-flop gives edge-triggered behaviour. An incomplete `case`/`if` in a combinational Verilog block silently creates a latch.
- **Hold violations do not depend on clock frequency.**
- **CLA gate counts**: gᵢ/pᵢ are one level, block P one more AND, block G two more (AND–OR), the second-level carry two more: 5 for 16 bits.
- **Moore vs Mealy timing**: Mealy outputs appear in the cycle of the triggering input; Moore outputs one cycle later.

### Cheat sheet

```text
De Morgan          (A+B)' = A'B'        (AB)' = A'+B'
Distributive (2)   A + BC = (A+B)(A+C)
Absorption         A + AB = A           A + A'B = A + B
Full adder         S = a⊕b⊕c            Cout = ab + ac + bc
Subtract           a - b = a + b' + 1   (Bnegate drives Binvert and CarryIn0)
ALU control        0000 AND  0001 OR  0010 add  0110 sub  0111 slt  1100 NOR
Overflow           CarryIn31 ⊕ CarryOut31
slt (robust)       Set = Sum31 ⊕ Overflow, routed to Less of bit 0
Zero               NOR of all result bits
CLA                gi = ai·bi   pi = ai+bi   c(i+1) = gi + pi·ci
Block              P = p3p2p1p0   G = g3 + p3g2 + p3p2g1 + p3p2p1g0
Delays             ripple 2n;  4-bit CLA carry out 3;  16-bit 2-level CLA carry out 5 (vs 32)
ROM                2^inputs × outputs bits
PLA                (inputs + outputs) × product terms
Mux 2^n:1          can implement any n-input function
Decoder n:2^n      output k = minterm k
Setup              T ≥ tcq + tcomb,max + tsetup + tskew
Hold               tcq,min + tcomb,min ≥ thold + tskew      (no T!)
DRAM refresh       interval per row = retention time / rows
FSM state bits     ceil(log2 S) binary, S one-hot
k-LUT              2^k configuration bits
```

## A.14 Practice designing and timing a small datapath

**Worked check.** A path has maximum clock-to-Q of 90 ps, combinational delay 450 ps, setup 70 ps, and a combined adverse clock margin of 40 ps. Minimum period is 650 ps, so the abstract frequency bound is approximately 1.54 GHz. A 600 ps target misses by 50 ps; improving combinational delay by 60 ps would leave 10 ps setup margin. Hold is still a separate check.

**Q: Does carry-out prove signed overflow?** No. Signed overflow depends on operand and result signs, or on the carry into and out of the sign bit differing.

**Q: How do you distinguish an intended register from an unintended latch empirically?** Inspect the inferred hardware and verify how its output responds while its enable or clock level remains unchanged; a functional test with incomplete stimulus can overlook the difference.

### Practice problems

**P1 (recall).** Simplify F = A'B'C + A'BC + AB'C + ABC' + ABC algebraically, then confirm with a K-map.

**Solution.** The four terms containing C cover every combination of A and B: A'B'C + A'BC + AB'C + ABC = C(A'B' + A'B + AB' + AB) = C. That leaves C + ABC'. By the identity X + X'Y = X + Y (with X = C, Y = AB), F = C + AB. On a K-map: the C = 1 columns (BC = 01 and 11, both rows) are a group of four → C; cells m6, m7 (A = 1, B = 1) → AB. Same answer.

**P2 (De Morgan, NAND-only).** Implement F = AB + CD using only 2-input NAND gates.

**Solution.** F = ((AB + CD)')' = ((AB)'·(CD)')' by De Morgan. So X = A NAND B, Y = C NAND D, F = X NAND Y: three NAND gates. Any two-level SOP becomes NAND–NAND this way.

**P3 (K-map with don't-cares).** A 4-bit input ABCD holds a BCD digit (10–15 never occur). Find a minimal SOP for "the digit is 3, 6 or 9".

**Solution.** F = Σm(3, 6, 9) + d(10–15). m3 = 0011 pairs with don't-care m11 = 1011 → B'CD. m6 = 0110 pairs with don't-care m14 = 1110 → BCD'. m9 = 1001 joins don't-cares m11, m13, m15 in a quad where A = 1 and D = 1 → AD. No two of m3, m6, m9 are adjacent, so three groups are the minimum. F = B'CD + BCD' + AD. Spot checks: m9 → AD = 1 ✓; m5 = 0101 → all three terms 0 ✓; m7 = 0111 → B'CD = 0, BCD' = 0, AD = 0 ✓.

**P4 (ALU tracing).** In a 4-bit version of the ALU, give Result, Zero and Overflow for subtract and for slt with a = 0101 (5) and b = 1101 (−3).

**Solution.** Subtract: a + b' + 1 = 0101 + 0010 + 1 = 1000. Carry into bit 3: the low three bits give 101 + 010 + 1 = 1000, so carry-in to bit 3 is 1; bit 3 adds 0 + 0 + 1 = 1 with carry-out 0. Overflow = 1 ⊕ 0 = 1 (5 − (−3) = 8 does not fit in 4-bit signed). Result 1000, Zero = 0. slt: the naive Set = Sum₃ = 1 would claim 5 < −3. Corrected Set = 1 ⊕ 1 = 0, so Result = 0000 and Zero = 1.

**P5 (carry lookahead).** For a 4-bit CLA with a = 1011, b = 0110, c0 = 1, compute gᵢ, pᵢ, c1–c4, P and G, and check against ordinary addition.

**Solution.** Written bit 3 first: g = a·b = 0010, so g1 = 1 and the others are 0; p = a + b = 1111. c1 = g0 + p0c0 = 0 + 1 = 1. c2 = g1 + p1g0 + p1p0c0 = 1. c3 = g2 + p2g1 + … = 0 + 1 = 1. c4 = g3 + p3g2 + p3p2g1 + … = 0 + 0 + 1 = 1. P = 1, G = p3p2g1 = 1, and c4 = G + P·c0 = 1 ✓. Check: 11 + 6 + 1 = 18 = 1 0010 in binary: carry out 1 ✓.

**P6 (ROM vs PLA sizing).** A combinational block has 6 inputs and 10 outputs. After minimisation the outputs need 14 distinct product terms. Compare ROM and PLA sizes.

**Solution.** ROM: 2⁶ × 10 = 640 bits. PLA: (6 + 10) × 14 = 224 crosspoints, about a third of the ROM. The ROM would win only if the function were dense (most minterms needed) or had to change often.

**P7 (FSM design).** Design a Moore machine with input X and output Z that asserts Z when X was 1 on at least the last two clock edges. Give the state table, an encoding and the equations.

**Solution.** States: A (last input 0, or start), B (exactly one 1 so far), C (two or more 1s in a row). A: X=0→A, X=1→B, Z=0. B: X=0→A, X=1→C, Z=0. C: X=0→A, X=1→C, Z=1. Encode A=00, B=01, C=11 (code 10 unused, a don't-care). On X = 0 the next state is always 00; on X = 1: 00→01, 01→11, 11→11. So N0 = X, N1 = X·Q0, Z = Q1. Trace X = 1,1,1,0,1: states A, B, C, C, A, B; Z = 0, 0, 1, 1, 0, 0 ✓ (Z rises in the cycle after the second consecutive 1).

**P8 (timing, multi-step).** A stage has t_cq = 50 ps (minimum 30 ps), longest logic 720 ps, shortest logic 10 ps, setup 40 ps, hold 60 ps, skew 25 ps. (a) What is the maximum frequency? (b) Is hold met? (c) A designer proposes slowing the clock to 1 GHz to fix any hold problem. Comment.

**Solution.** (a) T ≥ 50 + 720 + 40 + 25 = 835 ps, so f ≤ 1 / 835 ps ≈ 1.20 GHz. (b) 30 + 10 = 40 ps must be ≥ 60 + 25 = 85 ps: violated by 45 ps. (c) Slowing the clock relaxes only the setup inequality; the hold inequality has no clock period in it, so the violation remains. Add at least 45 ps of delay on the short path (or reduce skew).
