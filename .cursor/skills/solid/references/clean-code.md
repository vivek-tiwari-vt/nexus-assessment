# Clean Code Practices

Clean code is **easy to understand**, **easy to change**, **easy to test**, and **simple**. Design for users, customers, and developers — **developers read code 10× more than they write it.**

## Naming

1. **Consistency & uniqueness** — Same concept = same name. One name per concept.
2. **Understandability** — Domain language, not jargon.
3. **Specificity** — Avoid `data`, `info`, `manager`, `handler`, `processor`, `utils`.
4. **Brevity** — Short but clear.
5. **Searchability** — Unique, greppable.
6. **Pronounceability** — Say it in conversation.
7. **Austerity** — No filler (`userData` vs `user`, `UserClass` vs `User`).

## Object Calisthenics

1. **One level of indentation per method** — Extract methods.
2. **Don't use `else`** — Early returns, guard clauses, polymorphism.
3. **Wrap primitives** — Value objects for domain concepts (Email, Age, Money).
4. **First-class collections** — Class with a collection has no other instance variables.
5. **One dot per line (Law of Demeter)** — No `order.customer.address.city`; use `order.getShippingCity()`.
6. **Don't abbreviate** — If too long, the class does too much.
7. **Keep entities small** — Classes < 50 lines, methods < 10, files < 100.
8. **No more than two instance variables per class** — Compose smaller objects.
9. **No getters/setters as behavior** — Tell, don't ask. Objects have behavior, not just data.

## Comments

**Only explain WHY, not WHAT or HOW.** Prefer self-documenting code (rename, extract) over comments.

## Formatting

- Related code together; blank lines between concepts; important/public at top.
- Consistent indentation; max line length ~80–120.
- Code reads top-to-bottom like a story: high-level first, details below.
