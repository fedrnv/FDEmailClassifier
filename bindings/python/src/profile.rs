//! Strict, bounded Python representation of a host-selected model subset.
use super::invalid;
use fdemailclassifier_core::runtime::selected::SelectedModelProfile;
use pyo3::{
    prelude::*,
    types::{PyString, PyTuple},
};

/// No Python iteration, coercion or user-defined conversion is invoked.
pub(super) fn parse(value: Option<&Bound<'_, PyAny>>) -> PyResult<SelectedModelProfile> {
    let Some(value) = value else {
        return Ok(SelectedModelProfile::FULL);
    };
    let roles = value.downcast_exact::<PyTuple>().map_err(|_| invalid())?;
    if !(1..=3).contains(&roles.len()) {
        return Err(invalid());
    }
    let mut selected = [false; 3];
    for role in roles.iter() {
        let role = role.downcast_exact::<PyString>().map_err(|_| invalid())?;
        if role.len().map_err(|_| invalid())? > 32 {
            return Err(invalid());
        }
        let index = match role.to_str().map_err(|_| invalid())? {
            "provider_833" => 0,
            "provider_1234" => 1,
            "base_encoder" => 2,
            _ => return Err(invalid()),
        };
        if selected[index] {
            return Err(invalid());
        }
        selected[index] = true;
    }
    SelectedModelProfile::new(selected[0], selected[1], selected[2]).map_err(|_| invalid())
}
