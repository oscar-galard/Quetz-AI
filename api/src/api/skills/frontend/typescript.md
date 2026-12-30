# TypeScript (6.x, preparing for 7.x)

## When to use

Type-safe TS/TSX code, `tsconfig.json`, module resolution, and Vite builds.

## Current defaults (TypeScript 6.0)

- `strict` is now `true` by default; set `"strict": false` only to opt out.
- `types` defaults to `[]` — explicitly list global `@types` packages, e.g.
  `"types": ["node"]` or `"types": ["vite/client"]`.
- Deprecated or removed: `target: es5`, `moduleResolution: node10`/`classic`,
  `baseUrl`, `outFile`, `esModuleInterop: false`, `amd`/`umd`/`systemjs`.
- For bundled apps use `"module": "preserve"` + `"moduleResolution": "bundler"`;
  for Node ESM use `"module": "nodenext"` + `"moduleResolution": "nodenext"`.
- `es2025` target/lib and built-in `Temporal` types are available; `dom` is
  included by default when `lib` is omitted.

## Rules of thumb

- Vite transpiles TypeScript with esbuild and does **not** type-check. Run
  `tsc --noEmit` (or `tsc -b` with project references) in CI/build scripts.
- Use `import type` for type-only imports when `verbatimModuleSyntax` or
  `isolatedModules` is enabled.
- Validate external input with a schema (Zod or similar) and narrow `unknown`
  at boundaries; avoid `any` and non-null `!` assertions.
- Prefer `as const` unions over `enum`; keep `lib`/`types` minimal so global
  declarations don't leak across projects.

## Sources

- https://www.typescriptlang.org/docs/handbook/release-notes/typescript-6-0.html
- https://www.typescriptlang.org/docs/handbook/
- https://vite.dev/guide/features
