# CMake

- Source: https://cmake.org/cmake/help/latest/ + https://github.com/mohitmishra786/low-level-dev-skills/tree/main/skills/compilers/cmake
- Updated: 2026-12-29
- Scope: CMake 3.20+ for C/C++ projects

## Use when
Configuring/building C++ projects with CMake (this repo’s CLI currently uses a Makefile; use this when adding/migrating to CMake).

## Rules & API
- Minimum template:
  ```cmake
  cmake_minimum_required(VERSION 3.20)
  project(name VERSION 0.1.0 LANGUAGES CXX)
  set(CMAKE_CXX_STANDARD 23)
  set(CMAKE_CXX_STANDARD_REQUIRED ON)
  set(CMAKE_CXX_EXTENSIONS OFF)
  add_executable(app src/main.cpp)
  target_include_directories(app PRIVATE include)
  target_compile_options(app PRIVATE -Wall -Wextra -Wpedantic)
  ```
- Prefer target-based commands (`target_*`) over global (`include_directories`, `link_libraries`). Link with `target_link_libraries(app PRIVATE lib)`.
- Dependencies: `find_package(Pkg REQUIRED)` then link the imported target (e.g. `CURL::libcurl`). For fetched deps, `FetchContent` (pin a version/tag).
- Build: `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release` then `cmake --build build -j`.
- Options: `option(FOO "desc" OFF)`; config-specific flags via generator expressions / `CMAKE_BUILD_TYPE`.
- Tests: `enable_testing()` + `add_test()` / CTest; or integrate GoogleTest via FetchContent.

## Pitfalls
- Don’t hardcode compiler flags globally; use `target_compile_options/features` so consumers stay clean.
- `CMAKE_CXX_STANDARD` doesn’t guarantee enforcement without `CMAKE_CXX_STANDARD_REQUIRED ON`.
- Avoid `file(GLOB ...)` for sources (CMake won’t reconfigure on add/remove); list sources explicitly.
- Don’t mix build dirs/configs; keep out-of-source builds (`-B build`).

## Sources
- https://cmake.org/cmake/help/latest/guide/tutorial/
- https://cmake.org/cmake/help/latest/manual/cmake-commands.7.html
