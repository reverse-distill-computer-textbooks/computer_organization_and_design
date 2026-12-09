# Paired Python and Rust labs

## A · Decode and execute two RV32I instructions

- [Python model and tests](../examples/python/rv32.py)
- [Rust model and tests](../examples/rust/rv32.rs)

This is an architectural state model for `ADDI` and `BEQ`, not a complete emulator, data-path model, or cycle estimate. Read [instruction formats](02.md) and [datapaths](04.md) first. The [RV32I specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) fixes the fields, signed immediate, and instruction alignment rule. Without the compressed extension, base instruction alignment is four bytes, even though branch offsets encode multiples of two. Only a **taken** branch checks its target in this model.

Trace `0x00000463` at PC 12: both sources are x0; the B-immediate is +8, so the next PC is 20, not 24. `0xfe000ee3` then branches by −4 to 16. No instruction writes the register file on a branch. For `ADDI`, signed extension precedes register-width addition; overflow wraps, and writes to x0 do not change it.

Both suites check all 4,096 encoded B displacements and all 4,096 I-immediates, plus independent fixed words, wraparound, x0, unsupported words, and branch alignment. Encode/decode round trips alone can share a mistake, hence the fixed words.

## B · Compare direct and two-way cache placement

- [Python cache model](../examples/python/cache.py)
- [Rust cache model](../examples/rust/cache.rs)

Read [the memory hierarchy chapter](05.md). Both caches start empty and have four lines, 16 bytes each: four sets of one way versus two sets of two ways. The trace `0, 64, 0, 64, 0, 64` alternates two blocks mapping to the same set in both caches. Direct-mapped yields **0 hits / 6 misses**; two-way with true LRU yields **4 hits / 2 misses**. The equal capacity matters: the result shows an advantage of placement on this specific trace, not a larger cache. An offset within a line is not a new block. The tests separately check hit-refresh and eviction order.

Try a different trace before declaring a winner. This lab counts hits and misses, not elapsed cycles, dirty writebacks, coherence events, or power.

## Verification commands

```sh
python3 examples/python/rv32.py
python3 examples/python/cache.py --test -v
rustc --edition=2021 --test examples/rust/rv32.rs -o /tmp/cod-rv32-tests
/tmp/cod-rv32-tests
rustc --edition=2021 --test examples/rust/cache.rs -o /tmp/cod-cache-tests
/tmp/cod-cache-tests
```
