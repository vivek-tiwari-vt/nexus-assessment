# Testing Strategy

## Pyramid

**Unit** (many, fast) → **Integration** (some) → **E2E** (few). Most tests unit; few E2E.

## Test Types

**Unit:** One class/function, no externals, fast.

**Integration:** Multiple components; may use real DB; fewer.

**E2E:** Full system, user perspective; slow, brittle; critical paths only.

## Arrange-Act-Assert (AAA)

Arrange (set up) → Act (execute) → Assert (verify). Sometimes write backwards: Assert first, then Act, then Arrange.

## Test Naming

Concrete examples, domain language. Not "can add numbers" → "when adding 2 + 3, returns 5." Options: `should + behavior`, `when + then`, Given-When-Then.

## Test Doubles

**Dummy** — Passed but unused. **Stub** — Predefined return. **Spy** — Records calls. **Mock** — Verifies interactions. **Fake** — Simplified working impl (e.g. `InMemoryUserRepo`).

## By Layer

**Domain:** Unit tests, no mocks; business rules, value objects, entities.

**Application:** Integration with mocked infra; use case orchestration.

**Infrastructure:** Integration with real deps; DB, APIs.

## Contract Tests

Shared tests for interface compliance. Run against all implementations (in-memory, Postgres, etc.).

## Test Builders

Builders for test data (`OrderBuilder().withItems(...).paid().build()`).

## Mistakes

Testing implementation; too many mocks; shared state; no assertions; testing trivia; slow tests. Test behavior; use real objects when possible; isolate; assert meaningfully.
