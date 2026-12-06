//! Quantized shared preparation and its sealed role-operation capability.
//! No public admission, real-mail authority or publication fence is provided.

mod sealed;

#[cfg(feature = "llama-cpp-shared-lora")]
#[allow(unused_imports)] // Session and error types are the future internal boundary.
pub(crate) use sealed::{
    BoundGeneralPrompt, OwnedUsePair, QuantizedNativeInputs, QuantizedNativeSession,
    QuantizedRunError, UsePair,
};
#[allow(unused_imports)] // The opaque preparation types remain available internally.
pub(crate) use sealed::{
    QuantizedChecked, QuantizedExecutionIdentity, QuantizedFormat, QuantizedPrepared,
};
#[cfg(all(
    test,
    feature = "llama-cpp-shared-lora",
    feature = "synthetic-fixtures"
))]
pub(crate) use sealed::{test_cancel_after_recheck, test_panic_before_security_decision};
#[cfg(test)]
pub(crate) use sealed::{
    test_forge_original_adapter, test_forge_original_base, test_panic_during_identity,
};
