# R7 final native and generated-code review (staged, not built)

Target: AMD Ryzen 7 7735HS (Zen 3+, AVX2/FMA, 8C/16T), Debian 13, Cleanroom 1.12.2, GCC 16.2.0. Reviewed the exact R6 source commit d748fac9683a445a8d76c40f132a83604df82efb and the R7 staging patch. No compiler/Actions run started.

## Assembly inventory and implemented candidate

All 36 Linux x86 SVML files under src/jdk.incubator.vector/linux/native/libjsvml were retrieved and scanned for the exported l9 entry alignment: 18 operations, each with three double and two float l9 entries, totaling 90. The existing entries use .align 16,0x90. The candidate changes only those directives to .p2align 5,0x90 (32-byte alignment), with exact per-file symbol checks and a post-link dynamic symbol-address audit. No arithmetic instructions, polynomial coefficients, special-value handling, stack frames, unwind directives, constant tables, EVEX/AVX512 routines or dynamic dispatch are intentionally changed. Assembly layout can still affect code size, branch encodings and I-cache behavior; this is a candidate, not a measured speedup. It is not a line-by-line numerical proof of all SVML routines. A separate 18-operator smoke and paired local throughput harness compare against scalar StrictMath, float rounding, NaN, infinities and signed zero; 8 ULP is a conservative smoke tolerance, not a formal API accuracy certification. Confirm which intrinsics actually execute using JIT diagnostics. The compiler does not optimize handwritten machine instructions through LTO.

GNU assembler alignment reference: https://sourceware.org/binutils/docs/as.html ; Java 25 VectorOperators reference: https://docs.oracle.com/en/java/javase/25/docs/api/jdk.incubator.vector/jdk/incubator/vector/VectorOperators.html

## Generated machine code and memory paths

- vm_version_x86.cpp: existing AMD family >=17h enables unaligned/XMM array copies and FPU spilling when supported. MaxVectorSize follows CPU/OS AVX support; Zen 3 naturally stops at AVX2. Prefetch step already grows to cache-line size. Fast STOSB is capability/heuristic controlled. Do not force identical defaults on an arbitrary CI CPU or remove runtime dispatch. Keep user CLI overrides.
- globals_x86.hpp: C2 code-entry alignment is already 32 bytes, loop alignment 16. Added local comparisons for loop/entry alignment and fast STOSB; test actual instruction cache behavior, not merely flag counts.
- x86.ad, x86_64.ad and c2_MacroAssembler_x86.cpp: architecture selection and AVX limits are already guarded. A Zen 3-specific instruction-cost/register-allocation change would require observed hot methods, dependency chains, spill behavior and hardware counters. No evidence yet for replacing the scheduler/cost model.
- stubGenerator_x86_64.cpp: SIMD sort dynamically selects AVX2 or AVX512 based on detected CPU; retain the separate ISA boundary and existing AVX2 LTO.
- zBarrierSetAssembler_x86.cpp: load path computes effective address, tests colored pointer masks and invokes the slow path with that address. Store paths interact with C1/C2, relocation and atomic/medium-path state. Moving address calculation or removing spills/tests is not justified without register alias and relocation proofs, barrier stress tests and actual profiles. No speculative barrier changes.
- Allocation: TLAB, prefetch, array copy and fill, object initialization and GC worker policies remain workload dependent. The existing tuning harness plus added profiles provide isolated experiments. Existing defaults, heap and collector selection remain untouched.

## Residual tasks with explicit gates

1. On authorized R7 compilation, verify all compiler/audit gates, 90 ELF entry addresses, export ABI baseline, new vector numerical smoke and previous regressions. Preserve R6 as fallback; if a new gate fails, investigate before retry.
2. Run R6/R7 paired Minecraft measurements with the same world/modpack/8 GB ZGC/compact headers and thermal state. Run vector-benchmark.py separately; it is not an FPS benchmark and includes harness overhead.
3. Collect code cache/JIT/GC/perf profiles from actual hardware. For assembly instruction scheduling, identify demonstrably hot l9 routines and inspect disassembly; any instruction substitution must preserve live upper lanes, exception/special-value semantics, flags, register ABI and CFI. Validate numerical range and corner cases plus paired target measurements. Do not assume VEX replacement is harmless.
4. For C2 cost model/register allocation and ZGC paths, use actual hot methods and codegen traces, targeted upstream compiler/GC stress suites and full tier1 before adopting new source changes. No PGO, fast-math, relaxed aliasing, forced GC, or unverified changes to Java semantics.
5. External Debian/LWJGL/GPU libraries remain outside this JRE. No system or modpack changes.

All staged changes are uncompiled. Analysis covers the named assembly files' entry contexts and selected relevant HotSpot source paths, not every line of OpenJDK.
