//! Minimal external dynamic consumer for testing the process-origin marker.
use fdemailclassifier_core::runtime::selected::quantized_host_v1::HostRegistry;

#[unsafe(no_mangle)]
pub extern "C" fn fdec312_origin_probe() -> i32 {
    i32::from(HostRegistry::new(std::path::Path::new("/"), 1, 1).is_ok())
}
