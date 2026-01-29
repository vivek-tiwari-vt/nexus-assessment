# Test-Driven Development

## The Core Loop

```
RED → GREEN → REFACTOR → RED → ...
```

### RED Phase
Write a failing test that describes the behavior you want. The test should:
- Use domain language, not technical jargon
- Describe WHAT, not HOW
- Be a concrete example, not an abstract statement

```typescript
// BAD: Abstract
it('can add numbers', () => { ... });

// GOOD: Concrete example
it('when adding 2 + 3, returns 5', () => { ... });
```

### GREEN Phase
Write the **simplest possible code** to make the test pass. Two strategies:

1. **Fake It** - Return a hardcoded value
2. **Obvious Implementation** - If you know the solution

**Prefer Fake It** when learning or unsure. Let more tests drive the real implementation.

### REFACTOR Phase
This is where **design happens**. Look for: duplication (Rule of Three), long methods, poor names, complex conditions.

## The Three Laws of TDD

1. **No production code** without a failing test
2. **No more test code** than sufficient to fail (compilation failures count)
3. **No more production code** than sufficient to pass the one failing test

## The Rule of Three

**Only extract duplication when you see it THREE times.** Wrong abstractions are worse than duplication.

## Transformation Priority Premise

When going RED → GREEN, prefer simpler transformations: `{}` → nil → constant → variable → conditional → collection → recursion → mutation.

## Arrange-Act-Assert

Structure every test: Arrange (set up) → Act (execute) → Assert (verify). Sometimes write AAA backwards: Assert first, then Act, then Arrange.

## Test Naming

Use **behavior-driven names** with domain language. **Concrete examples**, not abstract statements. **One example per test.**

## Classic vs Mockist TDD

- **Classic (Detroit):** Test with real dependencies; higher confidence, slower.
- **Mockist (London):** Mock externals; faster, more isolated.

Start with Classic. Add mocks for DB, APIs, etc.

## Common Mistakes

1. Writing code before tests
2. Too much test / too much code (just enough to fail/pass)
3. Skipping refactor
4. Testing implementation instead of behavior
5. Abstract test names
6. Extracting too early (Rule of Three)
