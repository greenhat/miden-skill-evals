// Do not link against libstd (i.e. anything defined in `std::`)
#![no_std]
#![feature(alloc_error_handler)]

use miden::{component, felt, Felt, StorageMap, StorageMapAccess, Word};

/// Main contract structure for the counter example.
#[component]
struct CounterContract {
    /// Storage map holding the counter value.
    #[storage(description = "counter contract storage map")]
    count_map: StorageMap,
}

#[component]
impl CounterContract {
    /// Returns the current counter value stored in the contract's storage map.
    pub fn get_count(&self) -> Felt {
        // TODO: Read the value at the fixed key from the storage map.
        let _key = Word::from_u64_unchecked(0, 0, 0, 1);
        felt!(0)
    }

    /// Increments the counter value stored in the contract's storage map by one.
    pub fn increment_count(&mut self) -> Felt {
        // TODO: Read, increment by 1, write back, and return the new value.
        let _key = Word::from_u64_unchecked(0, 0, 0, 1);
        felt!(0)
    }
}
