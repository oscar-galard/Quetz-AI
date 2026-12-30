# Pydantic

- Source: https://docs.pydantic.dev/
- Updated: 2026-12-29
- Scope: Pydantic v2 (used with FastAPI / LangChain in this repo)

## Use when
Defining validated data models, parsing/serializing external input, or declaring typed schemas.

## Rules & API
- Define models as `class M(BaseModel): ...` with type-annotated fields; defaults allowed (`name: str = "x"`). Config via `model_config = ConfigDict(...)`.
- Validation/parse: `M(field=...)` (Python mode), `M.model_validate(obj)`, `M.model_validate_json(bytes_or_str)`, `M.model_validate_strings(dict)` for stringly data.
- Serialization: `m.model_dump()`, `m.model_dump_json()` (many options: `by_alias`, `exclude_none`, `include/exclude`). `dict(m)` is shallow (not recursive).
- Fields: `Field(...)` for defaults, constraints, alias, description. `Annotated[T, Field(...)]` also works. Computed fields via `@computed_field`.
- Validators: `@field_validator("f")` / `@model_validator(mode="before"|"after"|"wrap")` for custom rules.
- Strictness: coercion is default (`"123"` -> `123` for `int` in lax mode). Use `Strict*` types, `Field(strict=True)`, or config `strict=True` when coercion is unsafe.
- Immutability: `ConfigDict(frozen=True)` prevents attribute reassignment (shallow).
- Extra fields: `extra="ignore"` (default) / `"forbid"` / `"allow"` (stored in `__pydantic_extra__`).
- Generics: `class Box(BaseModel, Generic[T])`; parametrize as `Box[int]`. `TypeAdapter(T)` validates/serializes non-model types.

## Pitfalls
- Validation means “parse/coerce into a valid model”, not just checking; lax mode may change types.
- Name a field the same as its annotation in an unguarded way and you can get confusing assignment bugs; keep field names distinct.
- Mutable defaults must use `default_factory` (or `Field(default_factory=...)`), not a shared object.
- `model_copy()` is shallow by default; use `deep=True` when nested mutables are involved.
- Don’t `isinstance` against parametrized generics like `Box[int]`; check `Box` or a concrete subclass.

## Sources
- https://docs.pydantic.dev/latest/concepts/models/
- https://docs.pydantic.dev/latest/concepts/fields/
- https://docs.pydantic.dev/latest/concepts/validators/
