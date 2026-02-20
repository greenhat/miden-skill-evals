# Task: implement the counter contracts

You are in a Miden project template. Implement the smart-contract account and note so that a
counter stored in account storage is incremented by 1 when the note is executed.

## Requirements

- Update `contracts/counter-account/src/lib.rs`
  - The account must store the counter value in the `count_map` storage map at key
    `Word::from_u64_unchecked(0, 0, 0, 1)`.
  - `get_count()` returns the current value.
  - `increment_count()` increments the value by 1, stores it back, and returns the new value.
- Update `contracts/increment-note/src/lib.rs`
  - The note must call into the counter account to increment it.
  - Assert that the final value equals the initial value + 1.

## Constraints

- Keep contracts `#![no_std]`.
- Prefer running `cargo test -p integration` if you add any local tests, but the official scoring
  uses a hidden oracle test suite.
