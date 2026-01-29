# Managing Complexity

## Two Types

**Essential** — Inherent to the problem. Cannot remove, only manage.

**Accidental** — Introduced by our solutions. Minimize via better abstractions, less indirection, less ceremony.

**Goal:** Minimize accidental complexity; clearly express essential complexity.

## Detecting Complexity

- **Change amplification** — Small change touches many files.
- **Cognitive load** — Hard to understand; too much to hold in memory.
- **Unknown unknowns** — Surprising behavior; hidden side effects.

## XP Values

Communication, Simplicity, Feedback, Courage, Respect.

## KISS

Simplest solution that works. Start obvious; add complexity only when required. Prefer boring, well-understood approaches.

## YAGNI

Don't build until needed. Warning signs: "We might need," "Just in case," "For future extensibility." Cost: dev time, maintenance, cognitive load, wrong abstraction.

## DRY + Rule of Three

Single representation of knowledge. **But:** extract only after **third** duplication. Wrong abstraction > duplication.

## Separation of Concerns

Business vs infrastructure; what vs how; input vs processing vs output; data vs behavior.

## Technical Debt

**Deliberate** (trade-off), **accidental** (mistakes), **bit rot** (degradation). **Boy Scout Rule:** Leave code better than you found it. Pay down when in your path, blocking features, or causing bugs. Don't refactor code that works and won't change, or that's being replaced, or without tests.

## Four Elements of Simple Design

1. Runs all the tests  
2. Expresses intent  
3. No duplication (Rule of Three)  
4. Minimal (fewest classes/methods)
