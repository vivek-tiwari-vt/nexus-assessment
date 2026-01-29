# Code Smells & Anti-Patterns

Indicators that something **may** be wrong — design problems that make code hard to understand, change, or test.

## Categories

**Bloaters:** Long Method, Large Class, Long Parameter List, Data Clumps, Primitive Obsession → Extract Method/Class, Parameter Object, Value Objects.

**OO abusers:** Switch Statements, Parallel Inheritance, Refused Bequest, Alternative Classes → Polymorphism, Merge Hierarchies, Delegation.

**Change preventers:** Divergent Change, Shotgun Surgery → Extract Class, Move together.

**Dispensables:** Comments, Duplicate Code, Dead Code, Speculative Generality, Lazy Class → Rename/Extract, Delete, YAGNI, Inline.

**Couplers:** Feature Envy, Inappropriate Intimacy, Message Chains, Middle Man → Move Method, Hide Delegate, Inline.

## Common Smells & Fixes

| Smell | Symptom | Refactoring |
|-------|---------|-------------|
| Long Method | > 10 lines, multiple concerns | Extract Method |
| Large Class | > 50 lines, "and" in description | Extract Class |
| Long Parameter List | > 3 params | Introduce Parameter Object |
| Feature Envy | Method uses another class's data more than its own | Move Method |
| Primitive Obsession | Primitives for domain concepts | Value Objects |
| Switch on type | Repeated across codebase | Polymorphism |
| Speculative Generality | "Just in case" code | YAGNI — remove |

## Prevention

Follow Object Calisthenics, TDD, pair review, refactor continuously, SOLID, static analysis.

## When You Find a Smell

1. Confirm it's a problem.
2. Ensure test coverage before refactoring.
3. Refactor in small steps; keep tests passing.
4. Commit frequently.
