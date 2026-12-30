# C++ sanitizers

- Source: https://github.com/mohitmishra786/low-level-dev-skills/tree/main/skills/runtimes/sanitizers
- Updated: 2026-12-29
- Scope: GCC/Clang sanitizers for C++ (Linux)

## Use when
Debugging crashes, memory corruption, UB, or data races in C++.

## Rules & API
- Build with debug info: `-g -O1` (or `-O0`) plus:
  - ASan (addr/memory errors): `-fsanitize=address -fno-omit-frame-pointer`
  - UBSan (undefined behavior): `-fsanitize=undefined -fno-omit-frame-pointer`
  - TSan (data races): `-fsanitize=thread` (incompatible with ASan)
  - LSan (leaks): usually via ASan; or `-fsanitize=leak`
- Run the binary normally; sanitizer reports to stderr with stack traces. Use `ASAN_OPTIONS=...` / `UBSAN_OPTIONS=...` to tune.
- Combine ASan+UBSan in one build: `-fsanitize=address,undefined`. Run TSan as a separate build.
- Fix the first reported issue first (later ones can be fallout).

## Pitfalls
- TSan cannot be combined with ASan/LSan; use separate builds.
- Optimizations can hide bugs or obscure traces; prefer `-O1 -g`.
- Sanitizers find runtime issues only on executed paths—pair with good tests.
- False sense of safety: no sanitizer report != bug-free (UB/races can be missed).

## Sources
- https://clang.llvm.org/docs/AddressSanitizer.html
- https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html
- https://clang.llvm.org/docs/ThreadSanitizer.html
