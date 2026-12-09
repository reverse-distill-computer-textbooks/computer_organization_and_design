# Reading map

The [first RISC-V edition](https://shop.elsevier.com/books/computer-organization-and-design-risc-v-edition/patterson/978-0-12-812275-4) follows a useful debugging order: begin with an observed runtime, identify the instructions executed, then ask which hardware boundary limited them. Keep that order even when reading the chapters out of sequence.

![A diagram relating the ISA, processor, memory hierarchy, and runtime](../images/layers.svg)

## Where does the performance go?

- [Ch. 1: Measure a fixed workload](01.md). Compare elapsed time for the same work; distinguish clock period, cycles per instruction, and number of instructions.
- [Ch. 2: Read the software contract](02.md). Decode the register fields and immediate, track the program counter, and distinguish ISA rules from calling conventions.
- [Ch. 3: Follow the bits](03.md). Explain which output is mathematical and which is truncated or rounded. Know when overflow is relevant.
- [Ch. 4: Follow one instruction through the machine](04.md). Draw the state that must be read, updated, forwarded, or held when another instruction finishes later.
- [Ch. 5: Count memory traffic](05.md). Hold capacity constant while comparing placement; distinguish access latency, cache hit rate, bandwidth, and ownership of shared copies.
- [Ch. 6: Divide real work](06.md). Measure the serial bottleneck, balance partitions, and budget data motion before assuming more workers will help.

## Use the appendices as design references

[A](a.md) gives the gates and timing vocabulary. The original edition offers [B](b.md), [C](c.md), and [D](d.md) as web supplements. Read B alongside parallel workloads, C when deriving controller state, and D to compare design constraints across ISAs rather than memorizing mnemonics.

The [online contents preview](https://www.oreilly.com/library/view/computer-organization-and/9780128122761/xhtml/Contents.xhtml) duplicates the number 2.22 and drops a history number in chapter 3; the guide separates the preceding history sections as 2.21 and 3.11 and retains 2.22 and 3.12 for exercises. Publisher web material is labeled where relevant. The labs use the [ratified RV32I contract](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html), not assumptions about a specific modern core.

## A diagnostic to carry between chapters

A matrix traversal is slow after changing loop order, though the compiler emits about the same number of arithmetic instructions. Start by checking the address stride, cache misses per iteration, and the amount of useful data fetched per line. Then measure whether the runtime is dominated by latency or sustained transfer rather than relying on clock speed. Try the [paired labs](labs.md) to distinguish architectural execution from the cost of accessing data.
