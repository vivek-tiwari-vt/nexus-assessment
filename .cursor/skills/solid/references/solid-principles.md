# SOLID Principles

SOLID helps structure software to be flexible, maintainable, and testable. Reduces coupling, increases cohesion.

## S - Single Responsibility (SRP)

> "A class should have one, and only one, reason to change."

**Problem:** God objects — hard to test, change, understand.

**Apply:** One responsibility per class. If you say "and" when describing it, split it.

**Detection:** Multiple reasons to change? Can't describe without "and"? Different stakeholders touch different parts?

## O - Open/Closed (OCP)

> "Open for extension, closed for modification."

**Problem:** Modifying tested code for every requirement change.

**Apply:** Abstractions that allow new behavior via new classes, not edits. Add new shipping by creating `SameDayShipping implements ShippingMethod`, not adding `if` branches.

**Architecture:** New features = adding code, not changing existing code.

## L - Liskov Substitution (LSP)

> "Subtypes must be substitutable for their base types without altering correctness."

**Problem:** Subclasses that break expectations, forcing type-checks and special cases.

**Apply:** Subclasses honor the parent's contract. Same inputs/outputs, no surprising behavior.

**Insight:** Why you can swap `InMemoryUserRepo` for `PostgresUserRepo` — both honor `UserRepo`.

## I - Interface Segregation (ISP)

> "Clients should not depend on methods they do not use."

**Problem:** Fat interfaces → partial implementations, empty methods, throws.

**Apply:** Small, cohesive interfaces. Clients depend only on what they need.

**Detection:** `throw new Error("Not implemented")` or empty method bodies → interface too fat.

## D - Dependency Inversion (DIP)

> "High-level modules should not depend on low-level modules. Both depend on abstractions."

**Problem:** Tight coupling to DB, APIs, frameworks. Hard to test or swap.

**Apply:** Depend on interfaces; inject implementations.

**Dependency rule:** Dependencies point **inward** toward domain. Infrastructure → Application → Domain. Never inner → outer.

## Quick Reference

| Principle | One-Liner | Red Flag |
|-----------|-----------|----------|
| SRP | One reason to change | "This class handles X and Y and Z" |
| OCP | Add, don't modify | `if/else` chains for types |
| LSP | Subtypes substitutable | Type-checking in callers |
| ISP | Small, focused interfaces | Empty method implementations |
| DIP | Depend on abstractions | `new ConcreteClass()` in business logic |
