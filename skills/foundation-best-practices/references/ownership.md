# Ownership, places, and cleanup

Foundation has no garbage collector and no borrow checker hidden behind a runtime. Ownership is
visible in the source: a plain argument reads, `&` edits for the call, and `$` transfers. The
compiler rejects use-after-move, conflicting loans, escaping borrows, and dropped `Result` values.

## Bindings

- `const name = value` is immutable. `var name = value` is reassigned or is the editable root of
  an `&` borrow. `let` is retired and rejected.
- A binding is visible only after its initializer. Assignment to `const` is an error.
- Use `const` by default. Reach for `var` only when the binding changes or when an edit loan needs
  a mutable root.

## Places and calls

A borrow targets a *place*: a local, a field, an owned field reached through an owner, or an array
or slice element. A borrow is transient and call-scoped unless it is a closure capture.

| Source | Parameter | Meaning |
|---|---|---|
| `call(value)` | `fn f(value T)` | Read-only loan for the call; a copy type is copied |
| `call(&value)` | `fn f(&value T)` | One exclusive edit loan |
| `call($value)` | `fn f($value T)` | Ownership transfer; the place becomes unavailable |

- The call-site marker and the parameter marker must match.
- A temporary is already fresh, and a copy value keeps copy semantics, so neither needs `$`.
- Reads may coexist. An edit conflicts with every other read or edit of the same place.
- A borrow cannot be stored in a field, payload, or local, and cannot be returned.
- A `$self` method consumes its receiver. Every later use of that binding is rejected.
- Closure captures use the same spelling: `capture(value, &editable, $owned)`.

## Move and copy

Assignment and argument passing never clone.

- A struct copies only when every field is a copy type.
- `String`, `own T`, any struct or enum containing either, and any struct with a custom `drop` are
  move-only.
- Moving a composite clears its owner slots. Later scope cleanup of the source is inert.
- A field of a larger owner cannot be moved out independently. Move the whole value, or replace
  the field through a mutable place.

```foundation
// A message split into its payload and count.
struct Packet {
    payload String
    count i32
}

fn split($packet Packet) String {
    const Packet { payload count as itemCount } = packet
    discard itemCount
    payload
}
```

A complete struct pattern consumes the value and binds every field exactly once. `as` renames a
binding. A struct with a custom `drop` cannot be destructured.

## `new`, `own`, `view`, `edit`

- `own T` is the only exclusive heap owner. `own expression` allocates, moves the value in, and
  returns `own T`. Allocation failure panics; source cannot construct a null owner.
- `new Type { ... }` constructs a fresh owned value. Ownership is a property of the value and
  place, not part of the nominal type name.
- `view T` is a shared read borrow and `edit T` is an exclusive borrow in the compiler
  representation. Source parameters and calls use plain, `&`, and `$`; the retired word spellings
  `view`, `edit`, and `own` are rejected at call sites.
- An owner edge breaks an inline cycle: `Option<own Node>` is finite, while an inline
  `Option<Node>` is rejected.

```foundation
// A node in a finite singly linked chain.
struct Node {
    value i32
    next Option<own Node>
}

fn make(value i32) own Node {
    own Node { value = value next = .None }
}
```

## `replace` and assignment

`replace place with value` evaluates the replacement first, evaluates the place once, moves the
old value out, stores the replacement, and returns the old value. The target must be a mutable
local, field, or element; it cannot be a borrow parameter. If evaluating the replacement panics,
the place has not been evaluated or changed.

```foundation
// A movable value that a swap replaces.
struct Slot {
    value i32
}

fn swap() Slot {
    var slot = Slot { value = 1 }
    const old = replace slot with Slot { value = 2 }
    old
}
```

Direct assignment drops the old owned value before storing the new one. Compound assignment
(`+=`, `-=`, `*=`, `/=`, `%=`, `<<=`, `>>=`) takes the same edit loan and applies the same checked
arithmetic, division, and shift rules. `String += String` is the only String compound form.

## Arrays, slices, and indexing

- `[N]T` is a fixed array of `N` inline elements.
- `[T]` is a read-only sequence view; `&values [T]` is an editable sequence view.
- The index type is `usize`. A negative index is impossible at the type level; an out-of-bounds
  index panics at the active source location.
- Writing an element requires a `var` root or an `&` slice parameter.
- A drop-requiring element cannot move out independently; replacement drops the old element first.
- Passing a fixed array to `[T]` or `&name [T]` erases the length without allocation.

## Cleanup and recursion

- Live owners drop in reverse declaration order on normal block exit and return.
- `discard expression` consumes and drops an owned value immediately.
- A custom destructor is exactly `fn drop(&self) void`. It runs once, before generated field
  cleanup, cannot fail, cannot return an error, and cannot be called from source. Declaring it
  makes the struct move-only even when every field copies.
- `panic` is fatal and does not unwind: no drop glue runs.
- A long list or chain needs an iterative cleanup strategy, not recursive drop glue. `std.collections`
  already does this.

## Practical rules

- Prefer unique ownership. Reach for shared state only when the design truly shares it.
- Keep a graph's edges as stable IDs or handles and resolve them through an owned manager rather
  than storing borrows.
- Freeze a value after setup: build in a `var`, then bind it with `const`.
- Do not return a borrowed parameter as an owned value. Copy it explicitly with the standard
  operation (`text.Copy(value)` for a `String`) or change the signature.
