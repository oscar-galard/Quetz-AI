# C++ (modern, project: C++23)

- Source: https://en.cppreference.com/ + https://github.com/Jeffallan/claude-skills/tree/main/skills/cpp-pro + https://github.com/mohitmishra786/low-level-dev-skills/tree/main/skills/compilers/modern-c-cpp-standards
- Updated: 2026-12-29
- Scope: C++17/20/23 for CLI and systems code (this repo uses C++23)

## Use when
Writing/reading C++ in this repo (CLI tools, future ROCm host code).

## Rules & API
- Prefer RAII for all ownership (memory, files, sockets, curl handles). No manual `new`/`delete`; use `std::unique_ptr`/`std::shared_ptr` only when ownership semantics require it.
- Use standard containers/algorithms (`vector`, `string`, `optional`, `variant`, `span`, `string_view`) over raw pointers/arrays.
- Const-correctness: mark data/functions `const`/`noexcept` where true; pass read-only non-small params as `const&`/`std::string_view`/`std::span`.
- Error handling: throw typed exceptions at boundaries or return explicit error values; never ignore error codes. Destructors must not throw.
- C++23 features useful here: `std::expected` (if available) for error returns, `<print>`, `std::ranges` improvements, `std::string::contains`, `deducing this` (use sparingly).
- Concurrency: prefer `std::jthread`/`std::stop_token` over detached threads; protect shared state with `mutex`/`scoped_lock`; avoid data races (UB).
- Build flags (GCC/Clang): `-std=c++23 -Wall -Wextra -Wpedantic`; add sanitizers in debug (`-fsanitize=address,undefined`).

## Pitfalls
- Dangling views/spans: `string_view`/`span` do not own; never return a view to a local.
- Use-after-move: a moved-from object is valid but unspecified; don’t read its old value.
- Object lifetime with callbacks/threads (e.g. libcurl writes) — ensure the buffer outlives the call.
- Undefined behavior (signed overflow, OOB, data races) is silent; rely on warnings+sanitizers, not “it runs”.

## Sources
- https://en.cppreference.com/w/cpp
- https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines
