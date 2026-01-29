# Design Patterns

Reusable solutions to common design problems. Shared vocabulary.

**Don't force patterns.** Let them emerge from refactoring. Use when you recognize the problem, the pattern fits, it simplifies, and the team knows it.

## Creational

**Singleton** — One instance. Use sparingly; prefer DI.

**Factory** — Create without specifying exact class. Use when creation is complex or type-varying.

**Builder** — Construct complex objects stepwise. Use for many optional params, test data.

**Prototype** — Clone existing objects. Use when creation is expensive or you need copies with variation.

## Structural

**Adapter** — Make incompatible interfaces work together. Use for third-party or legacy.

**Decorator** — Add behavior dynamically. Use to extend without modifying.

**Proxy** — Control access. Use for lazy loading, auth, logging, caching.

**Composite** — Treat individuals and compositions uniformly. Use for trees (files/folders, UI).

## Behavioral

**Strategy** — Interchangeable algorithms. Use when multiple ways to do something, switchable at runtime.

**Observer** — Notify many about changes. Use for events, pub/sub.

**Template Method** — Algorithm skeleton; subclasses override steps.

**Command** — Encapsulate request as object. Use for undo/redo, queuing, logging.

## Anti-Patterns

God Object, Spaghetti Code, Golden Hammer, Premature Optimization, Copy-Paste. Match pattern to problem; avoid overuse.
