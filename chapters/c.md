# C · Mapping Control to Hardware

This appendix is an online supplement for the 2017 RISC-V edition.

## C.1 Separating the ISA from its controller

The ISA describes visible actions; control chooses the cycle-by-cycle signals that cause them. Write a resource inventory and a transition table before choosing implementation. A single-cycle design maximizes instruction work per cycle but may require duplicate hardware; a multicycle controller can share an ALU while taking several clocks.

## C.2 Deriving instruction signals from a truth table

A combinational decoder maps instruction fields and conditions into control signals without remembering earlier clocks. Encode defaults deliberately: an unrecognized instruction should not enable a register or memory write. For a tiny ALU selector, decide whether zero and carry are data outputs, control inputs, or both, then check the path for a combinational loop.

## C.3 Adding remembered phases with a state machine

Use registers to hold the current phase, combinational logic to compute the next phase, and outputs that command the datapath. Moore outputs depend on state; Mealy outputs also depend on inputs and may react sooner, but their timing and stability must be analyzed. An instruction waiting on memory must preserve its destination and not commit twice.

## C.4 Choosing next addresses rather than explicit arcs

A sequencer often advances a control address normally and selects another address after a condition or dispatch. A 16-entry store needs a 4-bit address; choosing its next value is separate from choosing datapath enables. This can regularize a controller built from many short routines, although an extra selector or lookup can constrain clock speed.

## C.5 Turning micro-operations into concrete fields

Map each micro-operation to mutually compatible bits or encoded fields. A wide word needs more storage but can drive resources directly; a narrower encoding trades storage for decode logic. An example 32-word store of 20-bit words is 640 bits before any parity, alignment, or implementation overhead. Verify that simultaneous writes to one destination are disallowed.

## C.6 Selecting control by cost and verification needs

Hardwired control suits regular actions with short timing paths; a table-driven approach can make varied instruction sequences easier to inspect. Compare storage, cycle count, path delay and update flexibility on the same instruction mix. The verification goal is unchanged: compare architectural commit traces, including reset and wait states.

## C.7 Worked check on a memory handshake

A load enters Wait with register write disabled. Memory indicates completion in cycle 4, and the response can remain high in cycle 5. When should write enable fire?

**Answer:** One design captures the response during the Wait→Commit transition, writes once in Commit, and then leaves Commit even if ready stays high. Use a trace that holds ready for both cycles; a repeated write exposes a missing state or handshake boundary.

[Exact-edition contents](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) · [Publisher companion](https://shop.elsevier.com/books/book-companion/9780128122754)
