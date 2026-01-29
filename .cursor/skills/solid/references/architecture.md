# Software Architecture

**Goal:** Add, change, remove, test, and deploy features with minimal friction. Dependencies point **inward** (toward domain).

## Vertical vs Horizontal

**Vertical (feature-first):** Organize by feature (`users/`, `orders/`). Changes stay in one slice.

**Horizontal (layers):** Presentation → Application → Domain → Infrastructure. Inner layers know nothing about outer.

## Dependency Rule

```
Infrastructure → Application → Domain
(outer)          (middle)      (inner)
```

Domain defines interfaces; infrastructure implements. Domain has zero infra dependencies.

## Contracts

Interfaces at boundaries. Multiple implementations (Stripe, PayPal, Mock) for same contract.

## Common Styles

- **Layered:** Presentation → Business → Persistence. Simple; can become big ball of mud.
- **Hexagonal (Ports & Adapters):** Domain at center, adapters at edges.
- **Clean Architecture:** Entities → Use Cases → Interface Adapters → Frameworks & Drivers.

## Feature-Driven Structure

**Frontend:** `features/auth/`, `features/checkout/` with components, hooks, services, types; `shared/` for truly shared pieces.

**Backend:** `modules/users/` with `domain/`, `application/`, `infrastructure/`, `presentation/`; `shared/` for shared domain and infra.

## Walking Skeleton

Minimal end-to-end slice, deployable from day one. Prove architecture; then flesh out.

## Testing by Layer

Domain: unit tests (most). Application: integration with mocked infra. Infrastructure: integration with real deps. E2E: critical paths only.

## Red Flags

Circular dependencies; domain depending on infrastructure; framework in business logic; no clear feature boundaries; shared mutable state; "util" packages that grow forever; DB schema driving domain.
