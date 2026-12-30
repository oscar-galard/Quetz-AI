# C++ project setup

- Source: https://github.com/MehdiJenab/my-skills/tree/main/cpp-project-setup
- Updated: 2026-12-29
- Scope: small C++ CLI/service layout (this repo: C++23, Makefile)

## Use when
Bootstrapping or restructuring a C++ project.

## Rules & API
- Layout (simple):
  ```
  include/<proj>/   public headers
  src/              .cpp + private headers
  tests/            test mains
  Makefile or CMakeLists.txt
  ```
- Separate interface from impl: headers declare, .cpp define. Keep `main` thin (wire deps, call app).
- Compile with warnings on: `-std=c++23 -Wall -Wextra -Wpedantic -O2` (release) / `-g -O0 -fsanitize=address,undefined` (debug).
- One responsibility per type/file; prefer value types and RAII. Expose dependencies via constructors (easy to test).
- For this repo's CLI (Makefile): targets `all/clean/test`; compile objects per source, link once; track headers as deps.

## Pitfalls
- Header-only everything slows builds and tangles deps; use .cpp for non-trivial impl.
- Don’t put `using namespace std;` in headers.
- Missing sanitizer/debug build makes UB bugs expensive—keep a debug target.

## Sources
- https://isocpp.github.io/CppCoreGuidelines/CppCoreGuidelines
- https://github.com/MehdiJenab/my-skills/tree/main/cpp-project-setup
