# React + TypeScript (React 19, Vite)

## When to use

React components, hooks, props/event typing, Vite `react-ts` setup, and UI
performance.

## Setup and typing

- Scaffold with `npm create vite@latest -- --template react-ts`. Vite's template
  splits config into `tsconfig.json`, `tsconfig.app.json` (app code,
  `"types": ["vite/client"]`), and `tsconfig.node.json`.
- Install `@types/react` and `@types/react-dom`; set `jsx` and include `dom`
  in `lib`. Any file containing JSX must be `.tsx`.
- Props: `interface` / `type`; children as `React.ReactNode`, inline styles as
  `React.CSSProperties`, extracted DOM handlers as
  `React.ChangeEvent<HTMLInputElement>` or `React.*EventHandler<T>`.
- Hooks: `useState` infers from initial state — pass a type argument for unions
  (`useState<Status>("idle")`). Derive values during render instead of
  `useEffect`; prefer React Compiler / `startTransition` before manual
  `useMemo`/`useCallback`.

## React 19 specifics

- `ref` is a normal prop on function components — no `forwardRef` wrapper.
- `useActionState`, `useOptimistic`, and `useFormStatus` handle form actions
  and optimistic UI; `use()` can read promises/context during render.

## Performance (from Vercel's react-best-practices, MIT)

- Parallelize independent awaits with `Promise.all`; check cheap conditions
  before awaiting.
- Import directly instead of through barrel files; dynamically load heavy
  components.
- Don't define components inside components; hoist static JSX out of render.
- Prefer primitive effect dependencies and `startTransition` for non-urgent
  updates.

## Sources

- https://react.dev/learn/typescript
- https://react.dev/blog/2024/12/05/react-19
- https://vite.dev/guide/features
- https://github.com/vercel-labs/agent-skills/tree/main/skills/react-best-practices
