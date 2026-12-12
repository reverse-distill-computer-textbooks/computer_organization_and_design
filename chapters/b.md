# B · Graphics and Computing GPUs

*Web supplement for the 2017 first RISC-V edition; see the [Elsevier companion](https://shop.elsevier.com/books/book-companion/9780128122754). Device discussions use the historical model for illustration, not as buying guidance.*

## Learning outcomes

After working through this appendix you should be able to:

- Describe a CPU + GPU system, the logical graphics pipeline, and why a unified array of programmable processors replaced fixed per-stage hardware.
- Write and launch a CUDA-style kernel: compute a thread's global index from `blockIdx`, `blockDim` and `threadIdx`, size the grid, guard the tail, and use shared memory with `__syncthreads()`.
- Explain SIMT execution in warps, the cost of branch divergence, and how multithreading hides memory latency; compute occupancy from per-SM resource limits.
- Predict memory transactions for coalesced and uncoalesced warp accesses and shared-memory bank conflicts.
- Explain GPU floating-point behaviour (formats, FMA, special-function units, order of evaluation).
- Work through a parallel reduction and a tiled matrix multiply, counting steps, global loads and arithmetic intensity.

**Notation.** Kernels below are original *pseudo-CUDA*: CUDA-like C used to show the ideas. They follow CUDA's model (kernels, grids, blocks, threads, shared memory, barriers) but are not offered as tuned production code. Their algorithms were checked by simulating the blocks and threads in Python.

## B.1 Why throughput-oriented hardware exists

Graphics workloads exposed large amounts of work across vertices, fragments, and pixels. A throughput architecture applies parallel resources to many useful operations in a given time, rather than minimizing one operation's latency. Use this framing to assess a candidate workload: a million mostly independent records is a better starting point than a single dependency chain.

**Two design philosophies.**

| | Latency-oriented CPU core | Throughput-oriented GPU |
|---|---|---|
| Goal | Finish one thread as fast as possible | Finish as many threads per second as possible |
| Area spent on | Large caches, branch prediction, out-of-order logic | Many simple ALUs, large register files |
| Hides memory latency by | Caches and speculation | Switching among thousands of resident threads |
| Memory system | Low latency | Very high bandwidth (wide GDDR/HBM interfaces) |

**A short evolution.** Early graphics hardware was a fixed-function pipeline. Around 2001 the vertex and pixel stages became programmable ("shaders"), first with separate processor types for each. Around 2006 (the GeForce 8800 generation, B.7) the processors were **unified**: one kind of programmable processor runs vertex, geometry and pixel programs. Once the processors were general and programmable, languages such as **CUDA** (2007) and OpenCL exposed them for general-purpose computing ("GPU computing", earlier "GPGPU"). A **heterogeneous** system pairs a latency-oriented CPU with a throughput-oriented GPU and runs each part of a program on the processor that suits it.

## B.2 Host and accelerator responsibilities

A host typically manages program orchestration and a GPU executes parallel kernels. Some systems share physical memory, while others communicate across a device interconnect; sharing storage does not make synchronization unnecessary. Consider data placement and launch overhead before offloading, especially for short tasks that would otherwise finish quickly on the host.

**System organizations.**

- **Discrete GPU**: its own DRAM (graphics memory), connected to the CPU's chipset through PCI Express. Data must be copied across the link; the link is much slower than either side's memory.
- **Integrated GPU / unified memory architecture (UMA)**: CPU and GPU share one system memory. No copies are needed, but the GPU gets only part of a lower-bandwidth memory system.

**The logical graphics pipeline** (Direct3D 10 / OpenGL era):

```text
input assembler -> vertex shader -> geometry shader -> setup & rasterizer
                -> pixel (fragment) shader -> raster operations (blend, depth test) -> frame buffer
```

Vertex shaders transform each vertex (position, lighting); the geometry shader can add or drop primitives; the rasterizer turns triangles into pixel fragments; pixel shaders compute each fragment's color, typically sampling **textures**; raster operation units (ROPs) blend fragments into the frame buffer. Shader stages are programmable; the rest is fixed function.

**Why unify the processors: worked example 1.** A GPU has 32 processors. Design A dedicates 8 to vertex work and 24 to pixel work; design B lets any processor run either. Work is measured in processor-time units.

```text
                  vertex work  pixel work   design A time                 design B time
frame 1 (detail)       80          240      max(80/8, 240/24) = 10        320/32 = 10
frame 2 (geometry)    240           80      max(240/8, 80/24) = 30        320/32 = 10
```

When the mix changes, fixed partitioning leaves processors idle (in frame 2 the 24 pixel processors finish in 3.3 units and wait). The unified array load-balances dynamically, so time depends only on total work.

**Offload decision: worked example 2.** A filter reads a 256 MB image and writes 256 MB back. The link sustains 16 GB/s, so each copy takes 256 MB / 16 GB/s = 16 ms. The GPU kernel takes 4 ms; the CPU takes 50 ms.

```text
one shot on GPU:   16 (copy in) + 4 (kernel) + 16 (copy out) = 36 ms   vs CPU 50 ms -> 1.39× faster
if the CPU took 25 ms instead:                                36 ms  vs 25 ms  -> GPU loses
10 filters, data kept on the GPU:  16 + 10×4 + 16 = 72 ms    vs CPU 500 ms     -> 6.9× faster
```

The transfer cost is amortized only when data stays resident across several kernels.

## B.3 Organizing a kernel into work items

Write one logical work item, then map independent items to threads grouped into cooperating blocks or workgroups. Threads within a group may share temporary storage and synchronize under the programming model. Use a separate pass or a supported device-wide coordination mechanism if groups must exchange results; arbitrary groups cannot assume an execution order.

### The CUDA programming model

- A **kernel** is a function that runs on the GPU, written as the code for **one thread**. CUDA marks it `__global__`. The host launches it with an execution configuration: `kernel<<<gridDim, blockDim>>>(args)`.
- **Thread**: one instance of the kernel, with its own registers and private (local) memory.
- **Thread block** (CTA, cooperative thread array): up to a hardware limit of threads (512 on the GeForce 8800 generation, 1024 on later ones) that run on the same multiprocessor, can share **shared memory**, and can synchronize with the barrier `__syncthreads()`.
- **Grid**: all the blocks of one kernel launch. Blocks must be **independent**: they may run in any order, concurrently or one after another. This independence is what lets the same program scale transparently from a GPU with 2 multiprocessors to one with 100.
- **Built-in variables**: `threadIdx` (thread's position in its block), `blockIdx` (block's position in the grid), `blockDim` (block size), `gridDim` (grid size), each with `.x`, `.y`, `.z` components.
- **Global index** (1D): `i = blockIdx.x * blockDim.x + threadIdx.x`. In 2D: `row = blockIdx.y * blockDim.y + threadIdx.y`, `col = blockIdx.x * blockDim.x + threadIdx.x`.
- **Synchronization**: `__syncthreads()` waits until every thread of the *block* reaches it, and makes their shared-memory writes visible. There is no barrier across blocks inside a kernel; the boundary between two kernel launches is the global barrier. **Atomic** operations (for example `atomicAdd`) let threads of different blocks update one word safely.

**Memory spaces.**

| Space | Scope | Lifetime | Where | Notes |
|---|---|---|---|---|
| Registers | One thread | Thread | On chip | Fastest; limited per multiprocessor |
| Local | One thread | Thread | Off-chip DRAM | Spilled registers and per-thread arrays; slow |
| Shared | One block | Block | On chip (per SM) | Low latency, programmer-managed scratchpad |
| Global | All threads and host | Application | Off-chip DRAM | Large, high bandwidth, long latency |
| Constant | All threads, read-only | Application | DRAM with on-chip cache | Fast when all threads read the same address |
| Texture | All threads, read-only | Application | DRAM via texture cache | Filtering and 2D-locality caching |

### Worked example 3: launching a pixel kernel

Brighten an 8-bit grayscale image of n pixels: out = min(255, gain × in + bias).

```c
__global__ void brighten(const unsigned char *in, unsigned char *out,
                         int n, float gain, float bias) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;   /* this thread's pixel */
    if (i < n) {                                     /* tail guard */
        float v = gain * in[i] + bias;
        out[i] = (unsigned char)(v > 255.0f ? 255.0f : v);
    }
}

/* host side */
int threads = 256;
int blocks  = (n + threads - 1) / threads;            /* ceiling division */
brighten<<<blocks, threads>>>(d_in, d_out, n, 1.2f, 10.0f);
```

For n = 1,000,000: blocks = ⌈1,000,000/256⌉ = 3907 (3906 blocks would cover only 999,936 pixels). Threads launched = 3907 × 256 = 1,000,192, so 192 threads fail the `i < n` test and do nothing; without the guard they would write past the end of `out`. With 32-thread warps that is 3907 × 8 = 31,256 warps. Thread 70 of block 2 handles pixel 2 × 256 + 70 = 582.

The host program around the kernel follows a fixed pattern: allocate device memory (`cudaMalloc`), copy inputs host → device (`cudaMemcpy`), launch, copy results device → host, free.

## B.4 Issuing instructions to resident groups

GPU execution hardware keeps multiple thread groups resident and can issue work from a ready group while another waits. Within a warp-like group, differing branch decisions may reduce useful lane activity. Use that distinction when optimizing: reducing memory stalls and reducing divergent lane usage address different performance bottlenecks, and higher occupancy alone need not improve either.

### The multithreaded multiprocessor

A **streaming multiprocessor (SM)** in the GeForce 8800 design contains: 8 **streaming processor (SP)** cores for integer and single-precision floating-point arithmetic; 2 **special function units (SFUs)** for transcendental functions and attribute interpolation; a **multithreaded instruction fetch and issue unit**; an instruction cache and a read-only constant cache; 16 KB of **shared memory**; and a register file of 8192 32-bit registers. It holds up to 768 threads (24 warps) at once, with zero-overhead switching because every resident thread's registers stay in the register file.

### SIMT: single instruction, multiple thread

- The SM creates, manages, schedules and executes threads in groups of 32 called **warps**. Threads of a block are assigned to warps in order: threads 0–31 form warp 0, 32–63 warp 1, and so on.
- Each cycle that it issues, the **warp scheduler** picks a warp whose next instruction has its operands ready (tracked by a scoreboard) and issues that instruction for all its active threads. On the 8800 an SM's 8 SPs execute a 32-thread warp instruction in 4 clocks.
- **SIMT versus SIMD.** A SIMD instruction exposes its width to software, which must pack data and handle branches with masks. In SIMT, each thread has its own registers and logically its own program counter; the programmer writes ordinary scalar code for one thread, and the hardware finds the lock-step parallelism. Correctness never depends on the warp size; only performance does.
- **Branch divergence.** When threads of one warp take different paths of a branch, the warp executes each path in turn with the threads not on that path disabled, then the paths **reconverge**. Different *warps* taking different paths costs nothing extra.
- Short branches are often compiled to **predicated** instructions (each instruction executes only for threads whose predicate is true), avoiding a branch at all.
- **PTX** is the GPU's virtual instruction set: compilers emit PTX, and the driver translates it to the native instruction set of the particular GPU. This keeps binaries portable across hardware generations, much as an ISA does for CPUs.

### Worked example 4: divergence cost

A warp executes `if (threadIdx.x % 4 == 0) A(); else B();` where A takes 20 cycles and B takes 10 cycles of issue.

- 8 threads take A, 24 take B, all in the same warp, so the warp runs A (20) then B (10): 30 cycles.
- Useful lane-cycles = 8 × 20 + 24 × 10 = 400; lane-cycles occupied = 32 × 30 = 960. SIMD efficiency = 400/960 = 41.7%.
- Rewriting the condition as `if (threadIdx.x < 64)` in a 128-thread block sends warps 0–1 down A and warps 2–3 down B. No warp diverges: each runs only its own path, 20 or 10 cycles.

The same idea covers loops: a warp runs a data-dependent loop as many times as its *slowest* thread needs.

### Latency hiding and occupancy

**How many warps hide memory latency?** This is coarse multithreading arithmetic from Chapter 6: if each warp issues W cycles of independent work before it must wait L cycles for memory, the SM stays busy when it has N ≥ 1 + L/W warps. With L = 400 cycles and 8 independent instructions after each load at 4 cycles each (W = 32): N ≥ 1 + 400/32 = 13.5, so 14 warps. The 8800 SM holds up to 24.

**Occupancy** = resident warps / maximum warps per SM. Resident blocks are limited by whichever resource runs out first.

### Worked example 5: occupancy on a GeForce 8800 SM

Per-SM limits: 768 threads, 8 blocks, 8192 registers, 16 KB shared memory. A kernel uses 256 threads per block, 12 registers per thread and 5 KB of shared memory per block (allocation granularity ignored).

```text
by threads:    768 / 256          = 3 blocks
by registers:  8192 / (256 × 12)  = 8192 / 3072 = 2.67 -> 2 blocks
by shared:     16 / 5             = 3.2  -> 3 blocks
by block cap:                       8 blocks
resident = min(3, 2, 3, 8) = 2 blocks = 512 threads = 16 warps -> occupancy 16/24 = 66.7%
```

Squeezing the kernel to 10 registers per thread: 8192 / 2560 = 3.2 → 3 blocks, 768 threads, 100% occupancy. Higher occupancy helps only if the kernel was short of warps to hide latency; if it is bandwidth-bound it will not speed up.

## B.5 Making parallel memory accesses count

Neighboring lanes accessing neighboring, suitably aligned addresses can often combine their requests, reducing traffic overhead. Scratchpad storage can increase reuse when a tile is read multiple times, but consumes capacity and may reduce how many groups fit concurrently. Use measured transaction and bandwidth data to decide whether layout or cooperative reuse is the better improvement.

**DRAM considerations.** GPU memory is built from many DRAM chips on a wide bus split into independent **partitions** (the 8800 has six 64-bit partitions = 384 bits). Addresses are interleaved across partitions so that streams of requests spread out. DRAM delivers bandwidth only in bursts of consecutive bytes, so the memory system rewards requests for whole aligned segments. The GPU also has an MMU (virtual-to-physical translation with TLBs), caches for textures and constants, and later generations add L1/L2 caches for global memory.

### Coalescing

When the 32 threads of a warp execute a load, the hardware combines their addresses into as few memory transactions as possible. Rules differ by generation; this note uses a simplified model in which memory serves **aligned 128-byte segments**, and also shows the count of **32-byte sectors** used by later GPUs.

### Worked example 6: transactions per warp load (4-byte floats)

```text
pattern (thread t reads)        bytes spanned    128-B segments   efficiency   32-B sectors   efficiency
a[t]          aligned                128               1             100%           4            100%
a[t + 1]      shifted by 1           128 (unaligned)   2              50%           5             80%
a[2t]         stride 2               256               2              50%           8             50%
a[32t]        stride 32 (a column)  4096              32               3.1%        32             12.5%
s[t].x        struct of 4 floats     512               4              25%          16             25%
```

Efficiency = 128 useful bytes / bytes transferred; for example the column walk transfers 32 × 128 = 4096 bytes to use 128. Fixes: change the data layout (structure of arrays instead of array of structures), make consecutive threads read consecutive words, or load a tile coalesced into shared memory and read it there in whatever order the algorithm needs.

### Shared memory and bank conflicts

Shared memory is divided into **banks** that can each serve one 32-bit word per cycle (16 banks on the 8800 generation, serving a half-warp; 32 on later GPUs). A word's bank = (word index) mod (number of banks). If threads of a warp access different words in the same bank, the accesses are serialized (an n-way conflict costs n cycles). All threads reading the *same* word is a broadcast, not a conflict.

### Worked example 7: bank conflicts in a tile (32 banks)

A block holds a 32 × 32 float tile `__shared__ float tile[32][32];` and each thread t of a warp reads `tile[t][c]` (walking down a column).

```text
word index = 32·t + c      bank = (32·t + c) mod 32 = c      -> all 32 threads hit bank c: 32-way conflict
pad the row:  __shared__ float tile[32][33];
word index = 33·t + c      bank = (33·t + c) mod 32 = (t + c) mod 32 -> 32 different banks: conflict-free
reading a row  tile[r][t]: bank = (32·r + t) mod 32 = t           -> conflict-free either way
stride 2       buf[2t]:    banks 0,2,4,...,30 each used twice     -> 2-way conflict
```

One unused column (32 × 4 = 128 bytes) removes the conflict entirely, the standard trick for transposes.

## B.6 Floating-point results depend on evaluation order

Finite-precision addition is not generally associative. A parallel reduction can therefore disagree slightly with a serial reduction even if both are correct under their specified ordering; fused multiply-add can also round differently from separate operations. Set numerical tolerances from the application and test difficult inputs, or choose a prescribed accumulation strategy when reproducibility is essential.

**Formats** (IEEE 754, see Chapter 3):

| Format | Sign / exponent / fraction bits | Bias | Largest finite | Machine epsilon |
|---|---|---|---|---|
| binary16 (half) | 1 / 5 / 10 | 15 | 65504 | 2⁻¹⁰ ≈ 9.77 × 10⁻⁴ |
| binary32 (single) | 1 / 8 / 23 | 127 | ≈ 3.40 × 10³⁸ | 2⁻²³ ≈ 1.19 × 10⁻⁷ |
| binary64 (double) | 1 / 11 / 52 | 1023 | ≈ 1.80 × 10³⁰⁸ | 2⁻⁵² ≈ 2.22 × 10⁻¹⁶ |

Half precision began as a storage format for textures and images (half the bandwidth and memory of single) and is now also used for machine-learning arithmetic. Encodings: 1.5 = 1.1₂ × 2⁰ → sign 0, exponent 0 + 15 = 01111, fraction 1000000000 → 0x3E00. The largest finite half is 0 11110 1111111111 = 0x7BFF = (2 − 2⁻¹⁰) × 2¹⁵ = 65504. 1/3 rounds to 0x3555 = 0.333251953125.

**GPU arithmetic features.**

- **Fused multiply-add (FMA)**: a × b + c with a single rounding. Faster and usually more accurate than separate multiply and add, but results differ from the two-step version. Some early GPUs had a multiply-add (MAD) that rounded the product before the add, matching neither the FMA nor a correctly rounded add.
- **Special function units** compute reciprocal, reciprocal square root, sine, cosine, base-2 logarithm and exponential by table lookup plus polynomial approximation. They are fast but accurate only to a stated error bound, not correctly rounded. Compilers offer "fast math" intrinsics that use them.
- **Texture units** perform filtering and interpolation in reduced precision.
- Early GPUs flushed single-precision **subnormals** to zero and supported fewer rounding modes; double precision arrived later and long ran at a fraction of the single-precision rate.

### Worked example 8: why GPU and CPU results differ

**FMA versus separate operations (binary32).** Let a = 1 + 2⁻¹². Exactly, a² = 1 + 2⁻¹¹ + 2⁻²⁴. Single precision has 23 fraction bits, so the spacing near 1 is 2⁻²³ and the 2⁻²⁴ term is exactly half a unit: a tie, rounded to even, giving fl(a × a) = 1 + 2⁻¹¹.

```text
separate:  t = fl(a*a) = 1 + 2^-11;   t - (1 + 2^-11) = 0
fused:     fma(a, a, -(1 + 2^-11)) = exact 2^-24 ≈ 5.96e-8, then one rounding (exactly representable)
```

**Order of summation.** 2²⁴ = 16,777,216 is where binary32's spacing reaches 2, so 2²⁴ + 1 is a tie that rounds back to 2²⁴.

```text
serial order   ((2^24 + 1) + 1) = (2^24) + 1 = 2^24            = 16,777,216
tree order      2^24 + (1 + 1)  =  2^24 + 2                    = 16,777,218
```

Both results follow IEEE rules exactly; only the grouping differs. A GPU reduction groups terms as a tree, which is usually *more* accurate than a long serial sum, but not bit-identical to it.

## B.7 GeForce 8800 as a design snapshot

The GeForce 8800 is a historical example of hardware organized around programmable, unified shader execution resources rather than a permanently dedicated processor pool for each shader stage. Study this example to see how flexible scheduling can accommodate changing workload mixes; avoid transplanting its device-specific limits to modern architectures.

**Organization (commonly published figures for the 8800 GTX).** 128 SP cores in 16 SMs; SMs paired into 8 texture/processor clusters, each sharing texture units; 6 ROP/memory partitions, each with a 64-bit GDDR3 interface (384 bits total); about 681 million transistors; shader clock 1.35 GHz. Per SM: 8 SPs, 2 SFUs, 768 resident threads, 8192 registers, 16 KB shared memory.

**Worked example 9: the 8800 by the numbers.**

```text
resident threads   16 SMs × 768                 = 12,288 threads
peak SP rate       128 SPs × 2 FLOP (multiply-add) × 1.35 GHz = 345.6 GFLOP/s
memory bandwidth   384 bits / 8 = 48 bytes per transfer × 1.8 G transfers/s = 86.4 GB/s
ridge point        345.6 / 86.4                 = 4 FLOP/byte
registers/thread at full occupancy: 8192 / 768  = 10.67 -> 10 registers
```

The ridge point of 4 means that a kernel needs about 4 FLOPs per byte fetched from DRAM to be compute-bound; B.8 shows that a naive matrix multiply gets only 0.25.

## B.8 Mapping data and dependencies to work groups

For image processing, start by assigning distinct output pixels to work items; introduce tiles if nearby outputs reuse input data. For a reduction, compute partial results locally and combine them in a further phase. Favor mappings with regular loads and explicit boundaries, and handle the last partial tile without assuming all inputs are valid.

### Application 1: parallel reduction (sum)

Each block sums 256 elements in shared memory with a tree, writes one partial sum, and further launches reduce the partials.

```c
#define BLOCK 256
__global__ void block_sum(const float *in, float *out, int n) {
    __shared__ float buf[BLOCK];
    int t = threadIdx.x;
    int i = blockIdx.x * BLOCK + t;
    buf[t] = (i < n) ? in[i] : 0.0f;          /* pad the last block with zeros */
    __syncthreads();
    for (int stride = BLOCK / 2; stride > 0; stride /= 2) {
        if (t < stride)
            buf[t] += buf[t + stride];        /* lower half absorbs upper half */
        __syncthreads();                      /* every thread reaches the barrier */
    }
    if (t == 0)
        out[blockIdx.x] = buf[0];             /* one partial per block */
}
```

`__syncthreads()` sits outside the `if`: a barrier that only some threads of a block reach is an error.

**Worked example 10: reducing 2²⁰ floats.**

```text
launch 1: 2^20 / 256 = 4096 blocks -> 4096 partial sums
launch 2: 4096 / 256 =   16 blocks ->   16 partial sums
launch 3:   16 elements -> 1 block (240 threads load padding zeros) -> total
rounds inside each block: log2(256) = 8, each followed by a barrier
total additions: 2^20 - 1 (same as serial), but depth only 3 launches × 8 rounds
```

The kernel boundary between launches is the global barrier that blocks cannot provide among themselves. (A Python simulation of these three launches on random integers reproduces the exact sum.)

**Why "t < stride" and not "t % (2·stride) == 0".** The alternative interleaved form, starting at stride 1 and doubling, keeps every thread whose index is a multiple of 2·stride. Count warp-instructions issued for the adds in one 256-thread block (8 warps):

```text
interleaved (t % (2s) == 0), s = 1,2,4,8,16,32,64,128:
  active warps 8, 8, 8, 8, 8, 4, 2, 1             = 47 warp issues, mostly divergent
sequential (t < s), s = 128,64,32,16,8,4,2,1:
  active warps 4, 2, 1, 1, 1, 1, 1, 1             = 12 warp issues
```

Same arithmetic, about 4× fewer warp issues, because inactive threads are grouped into whole idle warps instead of being scattered through every warp. (The sequential form's stride pattern also avoids shared-memory bank conflicts.)

A reduction is memory-bound: every input is read once and used for one add. On the 8800, reading 2²⁰ floats (4 MiB) takes at least 4,194,304 B / 86.4 GB/s ≈ 48.5 µs whatever the arithmetic, so the goal is to reach full bandwidth, not to save additions.

### Application 2: tiled matrix multiply

C = A × B for N × N single-precision matrices, row-major. **Naive kernel**: one thread per element of C, looping over k and reading `A[row*N + k]` and `B[k*N + col]` from global memory: 2 loads (8 bytes) per multiply-add (2 FLOPs), so AI = 0.25 FLOP/byte, and on the 8800 the bound is 86.4 × 0.25 = 21.6 GFLOP/s, about 6% of peak.

**Tiled kernel**: a block of T × T threads computes a T × T tile of C. It walks across the matching row of tiles of A and column of tiles of B; for each step, every thread loads one element of each tile into shared memory, the block synchronizes, and each thread does T multiply-adds from shared memory.

```c
#define T 16
__global__ void matmul_tiled(const float *A, const float *B, float *C, int N) {
    __shared__ float As[T][T];
    __shared__ float Bs[T][T];
    int tx = threadIdx.x, ty = threadIdx.y;
    int row = blockIdx.y * T + ty;            /* element of C owned by this thread */
    int col = blockIdx.x * T + tx;
    float acc = 0.0f;
    for (int p = 0; p < (N + T - 1) / T; p++) {          /* tiles along k */
        int ak = p * T + tx;                  /* column of A this thread loads */
        int bk = p * T + ty;                  /* row of B this thread loads */
        As[ty][tx] = (row < N && ak < N) ? A[row * N + ak] : 0.0f;
        Bs[ty][tx] = (bk < N && col < N) ? B[bk * N + col] : 0.0f;
        __syncthreads();                      /* tile fully loaded */
        for (int k = 0; k < T; k++)
            acc += As[ty][k] * Bs[k][tx];
        __syncthreads();                      /* everyone done before overwrite */
    }
    if (row < N && col < N)
        C[row * N + col] = acc;
}
/* launch: dim3 block(T, T); dim3 grid((N + T - 1) / T, (N + T - 1) / T); */
```

The zero padding handles N that is not a multiple of T; the guards stop out-of-range writes. Both barriers are needed: the first so no thread reads a tile element before it is loaded, the second so no thread overwrites a tile another thread is still reading. Neighboring `tx` values load neighboring addresses of A and B (coalesced), `As[ty][k]` is the same word for a whole row of threads (a broadcast), and `Bs[k][tx]` walks consecutive banks.

**Worked example 11: what tiling buys (N = 1024, T = 16).**

```text
naive global loads:  2 per multiply-add × N^3      = 2 × 1024^3 = 2,147,483,648 floats
tiled global loads:  each element loaded once per tile step, i.e. divided by T
                     2 × N^3 / T                    = 134,217,728 floats (16× fewer)
arithmetic intensity: 0.25 × T = 4 FLOP/byte        = the 8800's ridge point
shared memory per block: 2 tiles × 16 × 16 × 4 B    = 2 KB (shared memory alone would allow 8 blocks per SM; the 768-thread limit allows 3)
```

So tiling moves the kernel from 21.6 GFLOP/s-bound to the ridge, where the roofline no longer caps it below peak. A simulation of this kernel's block and tile logic in Python, for N = 48 and N = 50 (a non-multiple of 16), matches a reference matrix product, and its global-load count for N = 48 is 13,824 = 2 × 48³ / 16.

**Other mapped applications** (overview): **scan** (prefix sum) uses an up-sweep/down-sweep tree like the reduction and is a building block for **radix sort** and stream compaction; **N-body** simulation tiles bodies through shared memory so that each loaded body is reused by a whole block; **FFT** and dense linear algebra libraries apply the same tiling and coalescing principles.

## B.9 Avoiding misleading speed comparisons

Peak arithmetic rate is not end-to-end throughput. Data transfer, initialization, synchronization, and incomplete lane utilization can dominate small or irregular jobs. Compare complete workflows using equal-quality outputs, and distinguish cold one-shot latency from repeated processing with data already resident. Report the latter separately rather than letting it stand in for the former.

**Standard fallacies and pitfalls.**

- **Fallacy: GPUs are just SIMD vector multiprocessors.** SIMT threads are written as scalar code with independent control flow; hardware multithreading of thousands of threads, not vector length, hides latency; gather and scatter are the normal case. Vector concepts help, but the programming and execution models differ (Chapter 6, 6.6).
- **Fallacy: GPUs only run graphics programs.** Unified programmable processors and CUDA/OpenCL made them general-purpose for data-parallel work.
- **Fallacy: GPUs cannot run double-precision programs fast.** Early GPUs lacked double precision; later generations added it, at a rate that depends on the product line.
- **Fallacy: GPUs don't do floating point correctly.** Basic operations follow IEEE 754 formats and rounding; differences come from FMA, evaluation order and documented approximate special functions (B.6).
- **Pitfall: Just use more threads to cover longer memory latencies.** More threads need more registers and shared memory, which lowers what fits (B.4), and nothing helps once bandwidth is saturated; uncoalesced access wastes the bandwidth itself.
- **Pitfall: O(n) algorithms are difficult to speed up.** Work that touches each datum once (reduction, vector add) is bandwidth-bound; the speedup over a CPU is roughly the ratio of memory bandwidths, not of peak FLOPs, and transfers over the host link can erase it.
- **Pitfall: Ignoring the host link and launch overhead** (worked example 2).

## B.10 Decide from size, structure, and reuse

A promising GPU problem has enough ready work, manageable communication, and useful locality or arithmetic per byte. Begin with a correct baseline, then quantify the limiting resource before changing the algorithm. If the host has the data and needs immediate results from a small operation, preserving locality may matter more than adding nominal compute capacity.

**Checklist.**

1. Enough parallelism: tens of thousands of threads, so every SM has many warps.
2. Little divergence within warps; group similar work together.
3. Coalesced global access; tile into shared memory when data is reused.
4. Arithmetic intensity relative to the device's ridge point (B.7, Chapter 6 roofline).
5. Data resident on the device across kernels, or transfer time small relative to compute.
6. Required precision and reproducibility (B.6).

## B.11 Reading architecture examples in context

Use the supplement's examples to distinguish general principles (latency hiding, lane utilization, data reuse) from one generation's concrete implementation. When comparing devices, check the relevant hardware and programming manuals for the target. Start by making a workload estimate so a specification has context rather than becoming a performance prediction on its own.

Historical thread: fixed-function graphics accelerators, programmable shaders, unified processors and CUDA in the GeForce 8800 generation, then GPUs adding double precision, caches and error-correcting memory for scientific computing. Each step kept the principles above and changed the limits.

**Worked check.** A simple output uses two floating-point operations and streams 12 bytes from/to external memory with no reuse. Arithmetic intensity is 1/6 FLOP/byte. At 360 GB/s sustained memory bandwidth, its bandwidth ceiling is about 60 GFLOP/s even on a device capable of 6 TFLOP/s. Reaching that ceiling still depends on access efficiency and overheads.

**Q: Will doubling compute units double throughput in the example?** Not if sustained memory bandwidth and traffic per output remain the same.

**Q: Why can two valid reductions disagree in the last bits?** Each reduction groups terms differently, and each floating-point step can round.

## Common mistakes and exam traps

- Computing the grid size as n / blockDim (integer division drops the tail); use ⌈n / blockDim⌉ and guard with `if (i < n)`.
- Expecting `__syncthreads()` to synchronize the whole grid. It synchronizes one block; use separate kernel launches (or atomics) across blocks.
- Placing `__syncthreads()` inside a branch that not all threads of the block take.
- Calling divergence a problem between warps; it costs time only *within* a warp.
- Confusing shared memory (on chip, per block) with global memory (DRAM, all threads) or local memory (per thread, but in DRAM).
- Counting coalescing by elements rather than by aligned segments; an unaligned but contiguous warp access still needs two segments.
- Forgetting that a bank conflict needs *different* words in the same bank; the same word is a broadcast.
- Assuming higher occupancy always means faster code.
- Expecting bit-identical sums between a GPU tree reduction and a serial CPU loop, or between FMA and separate multiply-add.

## Cheat sheet

```text
global index (1D):   i = blockIdx.x*blockDim.x + threadIdx.x;   grid = ceil(n / blockDim)
global index (2D):   row = blockIdx.y*blockDim.y + threadIdx.y; col = blockIdx.x*blockDim.x + threadIdx.x
hierarchy:           grid -> blocks (independent, any order) -> warps of 32 -> threads
barrier:             __syncthreads() = per block; kernel boundary = global
divergence cost:     warp time = sum of times of all paths taken by its threads
SIMD efficiency:     useful lane-cycles / (32 × warp cycles)
warps to hide L:     N >= 1 + L/W  (W = issue cycles of independent work per warp)
occupancy:           min over threads, blocks, registers, shared memory limits / max warps
coalescing:          transactions = number of distinct aligned segments touched by the warp
bank:                (word index) mod #banks; pad [32][33] to fix column access
8800 GTX:            16 SM × 8 SP = 128 SP, 1.35 GHz, 345.6 GFLOP/s, 86.4 GB/s, ridge 4 FLOP/B
reduction:           log2(block) rounds per block; use t < stride; memory-bound
tiled matmul:        global loads 2N^3/T; AI(float) = 0.25·T FLOP/byte; shared = 2·T²·4 B
FP:                  half 1/5/10 (max 65504), single 1/8/23, double 1/11/52; FMA = one rounding
```

## Practice problems

**P1.** A kernel processes a 1920 × 1080 image with 2D blocks of 16 × 16 threads. How many blocks are launched in each dimension, how many threads in total, and how many of them are idle?

**Solution.** x: ⌈1920/16⌉ = 120 blocks (exact). y: ⌈1080/16⌉ = ⌈67.5⌉ = 68 blocks. Total blocks 120 × 68 = 8160; threads 8160 × 256 = 2,088,960. Pixels 1920 × 1080 = 2,073,600, so 15,360 threads are idle: the last block row covers rows 1072–1087, of which 1080–1087 (8 rows × 1920 columns = 15,360) are outside the image and must be guarded.

**P2.** In a 32-thread warp, `if (threadIdx.x < 8) X(); else if (threadIdx.x < 24) Y(); else Z();` with X = 12, Y = 6, Z = 6 cycles. What is the warp's time and SIMD efficiency? What if the block is 96 threads and the condition is on `threadIdx.x / 32` instead?

**Solution.** All three paths occur in one warp: 12 + 6 + 6 = 24 cycles. Useful lane-cycles = 8 × 12 + 16 × 6 + 8 × 6 = 96 + 96 + 48 = 240; occupied = 32 × 24 = 768; efficiency = 240/768 = 31.25%. With a warp-index condition each of the three warps follows one path: 12, 6 or 6 cycles, and every warp runs at 100% efficiency.

**P3.** A warp of 32 threads loads 8-byte doubles with thread t reading `d[t]`, where `d` is 128-byte aligned. How many 128-byte segments are touched? What if thread t reads `d[4t]`?

**Solution.** Contiguous: 32 × 8 = 256 bytes = 2 segments, 100% efficiency. Stride 4: addresses 0, 32, 64, …, 992, spanning 1024 bytes = 8 segments, each delivering 128 bytes for 4 useful doubles (32 bytes): efficiency 256/1024 = 25%.

**P4.** An SM allows 1536 threads, 16 blocks, 65,536 registers and 48 KB of shared memory (a hypothetical later-generation SM). A kernel uses 192-thread blocks, 32 registers per thread and 10 KB of shared memory per block. Find resident blocks and occupancy (48 warps maximum), and the limiting resource.

**Solution.** Threads: 1536/192 = 8. Registers: 65,536 / (192 × 32) = 65,536/6144 = 10.67 → 10. Shared: 48/10 = 4.8 → 4. Blocks cap: 16. Resident = 4 blocks = 768 threads = 24 warps; occupancy 24/48 = 50%, limited by shared memory. Cutting shared memory to 6 KB per block gives 8 blocks (threads become the limit) and 100%.

**P5.** With 16 shared-memory banks (8800 generation, conflicts counted per half-warp of 16 threads), a half-warp reads `s[3t]` for t = 0…15. Is there a conflict? What about `s[4t]`?

**Solution.** Banks = 3t mod 16: since 3 and 16 share no factor, t = 0…15 maps to 16 distinct banks: no conflict. For 4t mod 16 the banks are 0, 4, 8, 12 repeating, so each of those four banks is hit by 4 threads: a 4-way conflict, 4 cycles instead of 1. Odd strides are conflict-free with a power-of-two bank count.

**P6.** Using `block_sum` with 512 threads per block, how many launches are needed to reduce 10,000,000 floats, and how many blocks are in each?

**Solution.** Launch 1: ⌈10,000,000/512⌉ = 19,532 blocks (19,531 × 512 = 9,999,872 is too few). Launch 2: ⌈19,532/512⌉ = 39 blocks. Launch 3: 39 values fit in 1 block. So 3 launches with 19,532, 39 and 1 blocks; each block does log₂512 = 9 rounds.

**P7.** For the tiled multiply with T = 32 on 4-byte floats, what are the arithmetic intensity and the shared memory per block? On a GPU with 1 TFLOP/s and 250 GB/s, which kernel (naive, T = 16, T = 32) is memory-bound?

**Solution.** AI = 0.25 × 32 = 8 FLOP/byte; shared = 2 × 32 × 32 × 4 = 8 KB per block. Ridge = 1000/250 = 4 FLOP/byte. Naive (0.25): bound 62.5 GFLOP/s, memory-bound. T = 16 (AI 4): exactly at the ridge, 1000 GFLOP/s bound. T = 32 (AI 8): compute-bound. (Caches and other overheads change the real numbers; the roofline gives the bound.)

**P8.** Explain why `fma(x, y, -p)` where p = fl(x × y) is useful, using x = y = 1 + 2⁻¹² in binary32.

**Solution.** p = fl(x × y) rounds away the low part of the exact product; the FMA computes x × y − p exactly before its single rounding, recovering that lost part. Here the exact product is 1 + 2⁻¹¹ + 2⁻²⁴, p = 1 + 2⁻¹¹, and the FMA returns 2⁻²⁴ exactly, so p + 2⁻²⁴ represents the product with no error. A separate multiply and subtract returns 0. This "error-free transformation" is how GPUs implement extra-precise dot products and compensated sums.
