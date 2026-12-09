# A · The Basics of Logic Design

## A.1 Turning an instruction into a circuit

Treat a datapath as a collection of combinational functions connected by state elements. The combinational part computes candidates from current inputs; the storage elements define when a new value becomes architecturally visible. Use that separation when diagnosing a mismatch: a correct value appearing one cycle late points to a different bug from an incorrect value computed on the intended cycle.

## A.2 Three forms of the same Boolean function

Logic equations express dependencies compactly, truth tables specify every input case, and gates expose an implementation. For example, the two-input exclusive-or is 1 exactly when the inputs differ. Use a truth table as a small exhaustive test oracle, then use equations or a gate diagram to understand how the implementation computes it. A different equation may describe an equivalent circuit.

## A.3 Data selection and decoding without storage

A multiplexer chooses one of several data values; a decoder turns an encoded selector into individual enable signals. Both are combinational. Use a multiplexer for a datapath choice and a decoder when distinct consumers need named enables. In a two-input multiplexer with select s, the output is (not s AND d0) OR (s AND d1). No previous output is required.

## A.4 Describing concurrent behavior

Hardware descriptions specify behavior that exists concurrently. A SystemVerilog continuous assignment models continuously computed logic; an edge-triggered procedural block can describe a register. Use defaults or cover every branch in combinational blocks to avoid inferring state unintentionally. For clocked state updates, nonblocking assignment makes the intended evaluation of old values explicit in the usual synchronous coding style.

## A.5 Building one unit for several operations

An ALU can share operands and use an operation selector to choose among candidate results. Two's-complement subtraction reuses addition by complementing the second operand and setting the incoming carry to 1. Use separate predicates for carry-out and signed overflow: adding 7 and 1 in four bits yields 1000 with no carry-out, yet the signed result overflows.

## A.6 Computing carries in groups

For bit i, generate g = a AND b and propagate p = a XOR b give carry-out g OR (p AND carry-in). Expanding the recurrence avoids waiting for every previous bit serially; groups and trees control fan-in and wiring cost. Consider grouping when addition limits the clock period. For low-speed, area-limited work, a simple ripple structure may suffice.

## A.7 Clock edges organize observation

An edge-triggered design captures state on a clock transition and allows combinational signals to settle between transitions. The period limits time available for computation, while skew changes the actual launch-to-capture separation. Use a common clock and explicit clock enables for elementary designs; consider specialized clock-control cells only with implementation-specific timing and power review.

## A.8 Choosing how to store a bit or a word

A latch responds throughout its enabled interval; a flip-flop captures at an edge. Registers collect bits to store a word or state vector. Edge-triggered storage simplifies many small CPU designs because state updates align to an edge. A latch-based pipeline can intentionally borrow time across a phase boundary, but needs a timing methodology that accounts for transparency.

## A.9 Choosing static or refreshed storage

SRAM holds its value as long as power persists, without periodic refresh; DRAM stores charge that must be refreshed. SRAM is generally suited to small, fast arrays, while DRAM offers greater density for larger memories. Choose based on required latency, capacity, and energy, not merely on the name. Both lose ordinary stored contents without power.

## A.10 Logic with a remembered history

A finite-state machine represents relevant history with a finite state variable. Next-state logic takes current state and inputs; a Moore output depends only on state, whereas a Mealy output also depends on current inputs. Use explicit states when protocol legality depends on previous events, such as a response being permissible only after accepting a request.

## A.11 Checking a path against setup and hold

Setup analysis compares the latest arrival with the time data must be stable before capture. Hold analysis checks that the earliest arrival is not too soon after capture. Slowing the clock usually helps a single-cycle setup constraint but does not inherently fix a same-edge hold violation. Check both minimum and maximum path delays and include clock uncertainty.

## A.12 Configurable logic versus fixed silicon

An FPGA implements adaptable circuits using configured lookup tables, routing, and dedicated hardware resources. Use it for prototyping and changing requirements; a fixed ASIC can justify greater engineering expense for better area, energy, or volume economics. A k-input LUT directly represents a Boolean function of up to k inputs and holds 2^k configuration bits in that idealized model.

## A.13 Bringing logic, state, and timing together

A design needs three kinds of evidence: correct data transformations, correct state changes across cycles, and physical timing that makes those changes reliable. Use exhaustive input checking for very small functions, temporal assertions for protocol state, and implementation timing reports to evaluate the realized paths. No one of those validates the other two.

## A.14 Practice designing and timing a small datapath

**Worked check.** A path has maximum clock-to-Q of 90 ps, combinational delay 450 ps, setup 70 ps, and a combined adverse clock margin of 40 ps. Minimum period is 650 ps, so the abstract frequency bound is approximately 1.54 GHz. A 600 ps target misses by 50 ps; improving combinational delay by 60 ps would leave 10 ps setup margin. Hold is still a separate check.

**Q: Does carry-out prove signed overflow?** No. Signed overflow depends on operand and result signs, or on the carry into and out of the sign bit differing.

**Q: How do you distinguish an intended register from an unintended latch empirically?** Inspect the inferred hardware and verify how its output responds while its enable or clock level remains unchanged; a functional test with incomplete stimulus can overlook the difference.
