# B · Graphics and Computing GPUs

*Web supplement for the 2017 first RISC-V edition; see the [Elsevier companion](https://shop.elsevier.com/books/book-companion/9780128122754). Device discussions use the historical model for illustration, not as buying guidance.*

## B.1 Why throughput-oriented hardware exists

Graphics workloads exposed large amounts of work across vertices, fragments, and pixels. A throughput architecture applies parallel resources to many useful operations in a given time, rather than minimizing one operation's latency. Use this framing to assess a candidate workload: a million mostly independent records is a better starting point than a single dependency chain.

## B.2 Host and accelerator responsibilities

A host typically manages program orchestration and a GPU executes parallel kernels. Some systems share physical memory, while others communicate across a device interconnect; sharing storage does not make synchronization unnecessary. Consider data placement and launch overhead before offloading, especially for short tasks that would otherwise finish quickly on the host.

## B.3 Organizing a kernel into work items

Write one logical work item, then map independent items to threads grouped into cooperating blocks or workgroups. Threads within a group may share temporary storage and synchronize under the programming model. Use a separate pass or a supported device-wide coordination mechanism if groups must exchange results; arbitrary groups cannot assume an execution order.

## B.4 Issuing instructions to resident groups

GPU execution hardware keeps multiple thread groups resident and can issue work from a ready group while another waits. Within a warp-like group, differing branch decisions may reduce useful lane activity. Use that distinction when optimizing: reducing memory stalls and reducing divergent lane usage address different performance bottlenecks, and higher occupancy alone need not improve either.

## B.5 Making parallel memory accesses count

Neighboring lanes accessing neighboring, suitably aligned addresses can often combine their requests, reducing traffic overhead. Scratchpad storage can increase reuse when a tile is read multiple times, but consumes capacity and may reduce how many groups fit concurrently. Use measured transaction and bandwidth data to decide whether layout or cooperative reuse is the better improvement.

## B.6 Floating-point results depend on evaluation order

Finite-precision addition is not generally associative. A parallel reduction can therefore disagree slightly with a serial reduction even if both are correct under their specified ordering; fused multiply-add can also round differently from separate operations. Set numerical tolerances from the application and test difficult inputs, or choose a prescribed accumulation strategy when reproducibility is essential.

## B.7 GeForce 8800 as a design snapshot

The GeForce 8800 is a historical example of hardware organized around programmable, unified shader execution resources rather than a permanently dedicated processor pool for each shader stage. Study this example to see how flexible scheduling can accommodate changing workload mixes; avoid transplanting its device-specific limits to modern architectures.

## B.8 Mapping data and dependencies to work groups

For image processing, start by assigning distinct output pixels to work items; introduce tiles if nearby outputs reuse input data. For a reduction, compute partial results locally and combine them in a further phase. Favor mappings with regular loads and explicit boundaries, and handle the last partial tile without assuming all inputs are valid.

## B.9 Avoiding misleading speed comparisons

Peak arithmetic rate is not end-to-end throughput. Data transfer, initialization, synchronization, and incomplete lane utilization can dominate small or irregular jobs. Compare complete workflows using equal-quality outputs, and distinguish cold one-shot latency from repeated processing with data already resident. Report the latter separately rather than letting it stand in for the former.

## B.10 Decide from size, structure, and reuse

A promising GPU problem has enough ready work, manageable communication, and useful locality or arithmetic per byte. Begin with a correct baseline, then quantify the limiting resource before changing the algorithm. If the host has the data and needs immediate results from a small operation, preserving locality may matter more than adding nominal compute capacity.

## B.11 Reading architecture examples in context

Use the supplement's examples to distinguish general principles (latency hiding, lane utilization, data reuse) from one generation's concrete implementation. When comparing devices, check the relevant hardware and programming manuals for the target. Start by making a workload estimate so a specification has context rather than becoming a performance prediction on its own.

**Worked check.** A simple output uses two floating-point operations and streams 12 bytes from/to external memory with no reuse. Arithmetic intensity is 1/6 FLOP/byte. At 360 GB/s sustained memory bandwidth, its bandwidth ceiling is about 60 GFLOP/s even on a device capable of 6 TFLOP/s. Reaching that ceiling still depends on access efficiency and overheads.

**Q: Will doubling compute units double throughput in the example?** Not if sustained memory bandwidth and traffic per output remain the same.

**Q: Why can two valid reductions disagree in the last bits?** Each reduction groups terms differently, and each floating-point step can round.
