# D · A Survey of RISC Architectures for Desktop, Server, and Embedded Computers

This appendix is an online supplement for the 2017 RISC-V edition.

## D.1 Comparing historical architectural choices

Use this survey to compare choices that recur across instruction sets: operand location, instruction density, arithmetic lanes and compatibility. “Unique” is relative to this historical survey, not a claim about every later implementation. ISA features also do not guarantee actual implementation speed; compare representative compiled workloads under stated models.

## D.2 Matching addressing and layout to the workload

Register plus displacement suits stack and object fields; indexed forms can reduce address instructions on array workloads. Fixed formats can simplify decoding while variable or compact encodings reduce code size. For base address 96 and byte displacement 12 the effective address is 108; do not multiply an offset by word size unless the ISA specifies scaling.

## D.3 Establishing a small load/store baseline

Use a core of integer arithmetic, comparisons, branches and explicit memory loads and stores to identify what an extension changes. Evaluating A[i]+1 in memory may require address formation, a load, increment and store. A shorter assembly sequence is useful only if it preserves memory ordering and the same numerical meaning.

## D.4 Processing independent packed lanes

Multimedia extensions often place several small lanes in one wide register and operate on them in parallel. With four 8-bit lanes, four samples can be handled together in one packed operation, ignoring loads and tails. Saturation clips 250+20 to 255, while ordinary 8-bit wrap gives 14; choose the arithmetic the application expects.

## D.5 Matching signal-processing operations to kernels

Embedded DSP extensions may favor multiply–accumulate, saturation, and rounding. In a four-tap filter, four separate multiplies plus three adds can be expressed as four accumulation steps from zero if the numeric contract matches. Check accumulator width and rounding point before claiming that fused or wider arithmetic is bit-for-bit equivalent.

## D.6 Looking for recurring additions beyond the baseline

Count leading zeros, conditional selection, and additional bit manipulations can replace short instruction sequences on some ISAs. The useful test is a repeated kernel: compare total instructions, extra temporaries, and corner-case definitions. A compiler may need a feature test because a base ISA name does not guarantee that every extension exists.

## D.7 Recognizing wide MIPS architectural operations

MIPS-64 broadens integer operations and addresses relative to a narrower baseline; instructions with different width behavior can coexist. When moving a calculation, check sign extension from word-sized results and which load instruction extends a field. Doubling register width does not double a program’s memory throughput or change the number of bytes in a stored field.

## D.8 Relating Alpha's design choices to generated code

Alpha is a useful historical case of a 64-bit ISA with relatively simple operations and explicit handling of several low-level tasks. Earlier versions and later extensions differ, so code written for one machine should not assume all load sizes or operations exist on another. Check how the compiler handles narrower fields before attributing speed to width alone.

## D.9 Accounting for SPARC v9 register windows

Register windows let calls expose overlapping caller and callee register names, which can reduce ordinary save/restore traffic. Deeper call chains can require spill and fill support, so avoid assuming calls have a fixed memory cost. The calling convention still matters when comparing hand code, compiler output, and operating-system behavior.

## D.10 Seeing what PowerPC’s condition fields make explicit

PowerPC can retain several comparisons in different condition-register fields, rather than treating flags as one undifferentiated value. That can preserve separate decision results; the compiler must track which instruction writes or reads which field. In a two-condition predicate, inspect condition dependencies rather than deducing them from branch count alone.

## D.11 Looking at PA-RISC 2.0 through operand and control choices

PA-RISC is a useful comparison for ISA support for controlling which subsequent work takes effect and for operations that move or transform packed data. Treat a documented mechanism as a semantic choice, not a speed claim. Benchmark under the exact revision and compiled sequence; a feature's historical name does not identify all its uses.

## D.12 Distinguishing classic ARM from later ARM encodings

Classic 32-bit ARM designs illustrate conditionally executed instructions and instruction forms that combine shifts with arithmetic. Some short branchy patterns turn into predicated operations; unnecessary predication can still consume instruction resources. Do not generalize to every architecture carrying the Arm name, particularly across execution states and generations.

## D.13 Trading encoding space for Thumb code density

Thumb uses compact encodings for frequently used operations. Fewer available encoding bits can restrict operand choices or immediates; later profiles add mixed-width encodings. If an illustrative hot loop fits six 16-bit instructions, it takes 12 bytes rather than 24 for six 32-bit instructions, assuming it needs no extra operations.

## D.14 Reading SuperH as an embedded design choice

SuperH's compact fixed-width instruction tradition illustrates density as an engineering priority. A small encoding can reduce instruction fetch traffic while placing pressure on register fields and larger immediate values. Compare the complete compiled loop and any literal loads, not only the byte count of its short arithmetic operations.

## D.15 Interpreting M32R's short and long encodings

M32R includes both short and long instruction forms. Dense encodings and opportunities for parallel issue interact with constraints such as combinations of eligible operations and alignment. A code image with more short operations is not automatically faster; compare fetch grouping and data dependencies with a defined implementation.

## D.16 Using MIPS-16 as a compact alternative

MIPS-16 provides a dense encoding option with different operand and immediate tradeoffs from ordinary MIPS instructions. Ensure tooling, callable interfaces and mode transitions agree when combining code forms. A memory-constrained program may benefit from smaller code even if uncommon operations need longer sequences.

## D.17 Worked check on weighing density against work

One original loop uses eight 32-bit instructions; a compact alternative uses eleven 16-bit instructions and no extra loads. Compare bytes, then say what cannot be inferred.

**Answer:** The original takes 32 bytes and the alternative 22, a saving of 10 bytes or 31.25%. Dynamic instruction count rises from eight to eleven, so speed depends on fetch and execution behavior. Check cache fit, dependency timing and actual instruction mix before claiming a speedup.

[Exact-edition contents](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) · [Publisher companion](https://shop.elsevier.com/books/book-companion/9780128122754)
