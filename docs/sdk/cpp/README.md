# C++17 SDK for C ABI v1

Include `fdemailclassifier.hpp` from `bindings/cpp` with `include` on your
compiler's header search path. Link the matching
[`fdemailclassifier-ffi` C ABI v1 library](../../../crates/ffi/README.md)
for your target. On Windows, link its `.dll.lib` import library and make
the DLL available to the process. Define `FDEC_STATIC` when linking the
Windows static library.

An embedding host obtains a live session from Rust
`fdemailclassifier_ffi::register_runtime`. Transfer exclusive ownership of
that session to the wrapper. The version check and rejection of handle zero
happen before the transfer. C ABI v1 detects a stale or wrong-kind handle
when the session is first used.

```cpp
#include "fdemailclassifier.hpp"

std::string classify(FdecHandle transferred_session, std::string_view subject,
                     std::string_view body) {
    auto session = fdec::v1::Session::adopt(transferred_session);
    auto request = session.submit_fields(subject, body);
    return request.wait().json();
}
```

`submit_fields` takes UTF-8 views and accepts plain text or
`fdec::v1::BodyFormat::html`. `submit_mime` takes a view of the MIME bytes.
Both methods support one to three attempts, defaulting to one. Input views
must remain readable throughout submission. Keep the session alive until
its requests complete. `Request::cancel()` requests cooperative cancellation.
`Request::wait()` can yield its response once, and `Result::json()` copies
the schema-v1 JSON into a C++-owned string. The JSON is advisory metadata.

The three owners are move-only. Moving empties the source. Destruction frees
the handle, including during exception unwinding. Destroying a live request
also requests cancellation. `native_handle()` lends the opaque handle for
interop, and the wrapper still owns it. `release()` empties the wrapper
and transfers the obligation to free the handle to the caller. Keep the
library available while any wrappers are alive. Synchronize movement,
release and destruction with operations on the same C++ object.

Catch `fdec::v1::Error` for C status failures. `status()` preserves the
numeric C status, and `what()` owns a copy of the ABI's fixed diagnostic.
For example, a second wait after a successful wait reports `FDEC_CONSUMED`.
C++ exceptions are raised in the caller after C returns. Catch them inside
C++ if the caller is itself invoked through a C boundary.

Run the local Windows consumer with
`powershell -NoProfile -File examples/cpp/verify.ps1`. It links the fixture
DLL built from the repository and exercises release, destruction, error
translation, unwinding and cancellation with synthetic inputs. On Linux,
`sh examples/cpp/verify-linux.sh --compile-only` compiles the example and
consumer as C++17 objects.
