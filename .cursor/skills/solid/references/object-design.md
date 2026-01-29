# Object-Oriented Design

## Responsibility-Driven Design (RDD)

**Objects are defined by their responsibilities, not their data.**

**Finding objects:** Nouns → candidate objects; verbs → methods; domain concepts → value objects.

**Responsibilities:** What does it **know**? **Do**? **Decide**?

## Object Stereotypes

| Stereotype | Purpose | Example |
|------------|---------|---------|
| Information Holder | Holds data | User, Product, Address |
| Structurer | Relationships | OrderItems, UserGroup |
| Service Provider | Performs work | PaymentProcessor, EmailSender |
| Coordinator | Orchestrates | OrderFulfillmentService |
| Controller | Decisions, delegates | CheckoutController |
| Interfacer | Transforms between systems | UserAPIAdapter, DatabaseMapper |

**Two questions:** What pattern is this? Is it doing too much?

## Tell, Don't Ask

Command objects to do work. Don't interrogate and do the work yourself. The object with the data has the behavior.

## Design by Contract (DbC)

- **Preconditions** — Must hold before calling.
- **Postconditions** — Will hold after.
- **Invariants** — Always true about the object.

## Composition Over Inheritance

Prefer composition. Inheritance: tight coupling, fragile base class. Use inheritance only for true "is-a," framework needs, or Template Method.

## Law of Demeter

Only talk to immediate friends: `this`, parameters, objects you create, direct components. Not `a.getB().getC().getD()`.

## Value Objects vs Entities

**Value objects:** Defined by attributes, immutable, comparable by value (Money, Email, Address).

**Entities:** Have identity, mutable via methods, comparable by id (User, Order).

## Aggregates

Cluster of objects as one unit. **Aggregate root** = entry point; external code only references root; root enforces invariants. Never bypass root to modify inner state.
