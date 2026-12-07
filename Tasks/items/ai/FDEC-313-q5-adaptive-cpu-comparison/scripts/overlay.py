#!/usr/bin/env python3
"""Apply narrowly checked diagnostics to a private FDEC-313 diagnostic source copy."""


def replace_once(data, before, after):
    if data.count(before) != 1:
        raise ValueError("unexpected diagnostic input")
    return data.replace(before, after)


def rust_route(data):
    data = data.replace(b"\r\n", b"\n")
    macro = b'''#[cfg(all(test, feature = "synthetic-fixtures"))]
macro_rules! fdec313_log {
    ($($arg:tt)*) => {{ use std::io::Write as _; let _ = writeln!(std::io::stderr(), $($arg)*); }};
}
'''
    data = replace_once(data, b"trait SharedRoute {", macro + b"trait SharedRoute {")
    before = b"        result.map_err(|error| route_failure(error, control))"
    if data.count(before) != 2:
        raise ValueError("unexpected role mapping")
    general = b'''        #[cfg(all(test, feature = "synthetic-fixtures"))]
        {
            match &result {
                Ok(value) => fdec313_log!("FDEC313 role={} kind=general outcome={:?} status={:?} attempts={}",
                    if first { 0 } else { 1 }, value.origin, value.classification.status, value.attempts),
                Err(error) => {
                    let reason = match error {
                        QuantizedRunError::NativeContextLimit => "context",
                        QuantizedRunError::Verification(_) => "verification",
                        QuantizedRunError::Classifier(classifier::ClassifyError::BackendUnavailable) => "backend",
                        QuantizedRunError::Classifier(_) => "classifier",
                    };
                    fdec313_log!("FDEC313 role={} kind=general outcome=error status={} attempts=0", if first { 0 } else { 1 }, reason);
                }
            }
        }
''' + before
    security = b'''        #[cfg(all(test, feature = "synthetic-fixtures"))]
        {
            let reason = match &result {
                Ok(_) => "ok",
                Err(QuantizedRunError::NativeContextLimit) => "context",
                Err(QuantizedRunError::Verification(_)) => "verification",
                Err(QuantizedRunError::Classifier(_)) => "classifier",
            };
            fdec313_log!("FDEC313 role=2 kind=security outcome={}", reason);
        }
''' + before
    data = data.replace(before, general, 1)
    position = data.index(before) + len(before)
    suffix = data[position:]
    if suffix.count(before) != 1:
        raise ValueError("unexpected security mapping")
    data = data[:position] + suffix.replace(before, security, 1)
    data = replace_once(data, b'                    let first =\n', b'''                    #[cfg(all(test, feature = "synthetic-fixtures"))]
                    fdec313_log!("FDEC313 phase=first_begin context={}", config.context_tokens);
                    let first =
''')
    data = replace_once(data, b'                    let result = if job.strict_context\n', b'''                    #[cfg(all(test, feature = "synthetic-fixtures"))]
                    fdec313_log!("FDEC313 phase=first_end context={} context_error={}", config.context_tokens,
                        matches!(&first, Err(SharedRequestError::NativeContextLimit)));
                    let result = if job.strict_context
''')
    data = replace_once(data, b'                        drop(session);\n                        let mut bigger = match open_observed(', b'''                        drop(session);
                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        let fdec313_large_start = Instant::now();
                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=large_open_begin owners={}", crate::inference::test_shared_live_counts()[0]);
                        let mut bigger = match open_observed(''')
    data = replace_once(data, b'                        let retry = classify_observed(\n', b'''                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=large_open_done owners={} millis={}", crate::inference::test_shared_live_counts()[0], fdec313_large_start.elapsed().as_millis());
                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=retry_begin context={}", large.expect("checked").context_tokens);
                        let retry = classify_observed(
''')
    data = replace_once(data, b'                        drop(bigger);\n                        session = match open_observed(', b'''                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=retry_end context_error={}", matches!(&retry, Err(SharedRequestError::NativeContextLimit)));
                        drop(bigger);
                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        let fdec313_restore_start = Instant::now();
                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=restore_begin owners={}", crate::inference::test_shared_live_counts()[0]);
                        session = match open_observed(''')
    data = replace_once(data, b'                        retry\n                    } else {', b'''                        #[cfg(all(test, feature = "synthetic-fixtures"))]
                        fdec313_log!("FDEC313 phase=restore_done owners={} context={} millis={}", crate::inference::test_shared_live_counts()[0], config.context_tokens, fdec313_restore_start.elapsed().as_millis());
                        retry
                    } else {''')
    return data


def shim(data):
    data = data.replace(b"\r\n", b"\n")
    data = replace_once(data, b'struct Model {\n', b'''struct Model {
#ifdef FDEC_SHARED_TEST_COUNTERS
    int fdec313_role = -1;
#endif
''')
    data = replace_once(data, b'auto role = [&](llama_adapter_lora *adapter) -> std::unique_ptr<Model> {', b'auto role = [&](llama_adapter_lora *adapter, int role_index) -> std::unique_ptr<Model> {')
    data = replace_once(data, b'            result->shared = owner;\n', b'''            result->shared = owner;
#ifdef FDEC_SHARED_TEST_COUNTERS
            result->fdec313_role = role_index;
#else
            (void) role_index;
#endif
''')
    data = replace_once(data, b'            result->context = make_context(owner->model.get(), context_tokens, threads, 0);\n', b'''            result->context = make_context(owner->model.get(), context_tokens, threads, 0);
#ifdef FDEC_SHARED_TEST_COUNTERS
            if (result->context) {
                const int flags = observed_cache_flags(result->context.get(), owner->model.get());
                std::fprintf(stderr, "\\nFDEC313 cache role=%d flags=%d ubatch=%u\\n", role_index, flags, llama_n_ubatch(result->context.get()));
            }
#endif
''')
    for before, after in ((b'first = role(owner->first.get());', b'first = role(owner->first.get(), 0);'),
                          (b'second = role(owner->second.get());', b'second = role(owner->second.get(), 1);'),
                          (b'base_role = role(nullptr);', b'base_role = role(nullptr, 2);')):
        data = replace_once(data, before, after)
    before = b'''                                             tokens.data(), static_cast<int32_t>(tokens.size()), add_special, true);
            if (n < 0) return context_limit;'''
    after = b'''                                             tokens.data(), static_cast<int32_t>(tokens.size()), add_special, true);
#ifdef FDEC_SHARED_TEST_COUNTERS
            std::fprintf(stderr, "FDEC313 guard role=%d general=%d tokens=%d capacity=%zu\\n", model->fdec313_role, general, n, tokens.size());
#endif
            if (n < 0) return context_limit;'''
    data = replace_once(data, before, after)
    before = b'''        if (count + max_tokens > model->context_tokens) return context_limit;'''
    after = b'''#ifdef FDEC_SHARED_TEST_COUNTERS
        std::fprintf(stderr, "FDEC313 generation role=%d tokens=%zu context=%u reserve=%u\\n", model->fdec313_role, count, model->context_tokens, max_tokens);
#endif
        if (count + max_tokens > model->context_tokens) return context_limit;'''
    data = replace_once(data, before, after)
    before = b'''        if (llama_decode(context, llama_batch_get_one(tokens.data(), static_cast<int32_t>(count))) != 0) return stopped() ? cancelled : failure;'''
    after = b'''        const int fdec313_decode = llama_decode(context, llama_batch_get_one(tokens.data(), static_cast<int32_t>(count)));
#ifdef FDEC_SHARED_TEST_COUNTERS
        std::fprintf(stderr, "FDEC313 decode role=%d kind=general status=%d\\n", model->fdec313_role, fdec313_decode);
#endif
        if (fdec313_decode != 0) return stopped() ? cancelled : failure;'''
    data = replace_once(data, before, after)
    before = b'''        if (llama_decode(context, batch) != 0) return stopped() ? cancelled : failure;'''
    after = b'''        const int fdec313_security_decode = llama_decode(context, batch);
#ifdef FDEC_SHARED_TEST_COUNTERS
        std::fprintf(stderr, "FDEC313 decode role=%d kind=security status=%d tokens=%d context=%u\\n", model->fdec313_role, fdec313_security_decode, n, model->context_tokens);
#endif
        if (fdec313_security_decode != 0) return stopped() ? cancelled : failure;'''
    return replace_once(data, before, after)


def include_probe(data):
    data = data.replace(b"\r\n", b"\n")
    marker = b'include!(concat!(env!("CARGO_MANIFEST_DIR"), "/../../Tasks/items/ai/FDEC-313-q5-adaptive-cpu-comparison/scripts/probe.rs"));'
    if marker in data or data.count(b"mod worker_tests;") != 1 or data.count(b"fn fixture_q8_wide()") != 1:
        raise ValueError("unexpected probe parent")
    return data + b"\n" + marker + b"\n"
