#!/usr/bin/env python3
"""Deterministic test-only context, route and random-boundary instrumentation."""


def replace_once(data, before, after):
    if data.count(before) != 1:
        raise RuntimeError('unexpected source for diagnostic overlay')
    return data.replace(before, after)


def probe(data):
    data = data.replace(b'\r\n', b'\n')
    data = replace_once(data, b'fn fdec297_selected_q8_microbatch_probe()',
                        b'fn fdec298_selected_q8_context_probe()')
    data = replace_once(data, b'    let config = Configuration {\n        context_tokens: 2048,',
        b'    let requested_context: u32 = std::env::var("FDEC298_CONTEXT").unwrap().parse().unwrap();\n'
        b'    assert!([1280, 2048].contains(&requested_context));\n'
        b'    let config = Configuration {\n        context_tokens: requested_context,')
    return replace_once(data, b'"context":2048,"threads":2', b'"context":requested_context,"threads":2')


def route(data, addition):
    data = data.replace(b'\r\n', b'\n')
    data = replace_once(data,
        b'        result.map_err(|_| failure(control))',
        b'        #[cfg(test)]\n'
        b'        {\n'
        b'            use std::io::Write as _;\n'
        b'            match &result {\n'
        b'                Ok(value) => { let _ = writeln!(std::io::stderr(), "FDEC298 general role={} origin={:?} status={:?} attempts={}",\n'
        b'                    if first { 0 } else { 1 }, value.origin, value.classification.status, value.attempts); },\n'
        b'                Err(error) => {\n'
        b'                    let reason = match error {\n'
        b'                        crate::models::selected::manifest::shared::quantized::QuantizedRunError::Classifier(crate::classifier::ClassifyError::InputTooLong) => "InputTooLong",\n'
        b'                        crate::models::selected::manifest::shared::quantized::QuantizedRunError::Verification(_) => "Verification",\n'
        b'                        _ => "Other",\n'
        b'                    };\n'
        b'                    let _ = writeln!(std::io::stderr(), "FDEC298 general role={} origin=Error status={} attempts=0", if first { 0 } else { 1 }, reason);\n'
        b'                },\n'
        b'            }\n'
        b'        }\n'
        b'        result.map_err(|_| failure(control))')
    data = replace_once(data,
        b'        self.security_decisions(email, &original, &derivative, after, control)\n'
        b'            .map_err(|_| failure(control))',
        b'        let result = self.security_decisions(email, &original, &derivative, after, control);\n'
        b'        #[cfg(test)]\n'
        b'        {\n'
        b'            use std::io::Write as _;\n'
        b'            let _ = writeln!(std::io::stderr(), "FDEC298 security status={}", if result.is_ok() { "ok" } else { "error" });\n'
        b'        }\n'
        b'        result.map_err(|_| failure(control))')
    addition = addition.replace(b'\r\n', b'\n')
    if not data.endswith(b'\n}\n') or addition.count(b'fn fdec298_route_fallback_and_guard_failure()') != 1:
        raise RuntimeError('unexpected synthetic route test')
    return data[:-2] + addition + b'}\n'


def guard(data):
    data = data.replace(b'\r\n', b'\n')
    data = replace_once(data,
        b'        auto special_ids = [&](std::string_view value, bool add_special, std::vector<llama_token> &out) -> int {',
        b'#ifdef FDEC_SHARED_TEST_COUNTERS\n'
        b'        int fdec298_guard_call = 0;\n'
        b'#endif\n'
        b'        auto special_ids = [&](std::string_view value, bool add_special, std::vector<llama_token> &out) -> int {')
    return replace_once(data,
        b'                                             tokens.data(), static_cast<int32_t>(tokens.size()), add_special, true);\n'
        b'            if (n < 0) return context_limit;',
        b'                                             tokens.data(), static_cast<int32_t>(tokens.size()), add_special, true);\n'
        b'#ifdef FDEC_SHARED_TEST_COUNTERS\n'
        b'            std::fprintf(stderr, "FDEC298 guard role=%d general=%d call=%d tokens=%d capacity=%zu\\n",\n'
        b'                model->fdec297_role, general, fdec298_guard_call++, n, tokens.size());\n'
        b'#endif\n'
        b'            if (n < 0) return context_limit;')


def boundary(original, addition):
    original = original.replace(b'\r\n', b'\n')
    addition = addition.replace(b'\r\n', b'\n')
    if b'fn fdec298_context_boundaries()' in original or addition.count(b'fn fdec298_context_boundaries()') != 1:
        raise RuntimeError('unexpected technical boundary probe')
    return original + b'\n' + addition
