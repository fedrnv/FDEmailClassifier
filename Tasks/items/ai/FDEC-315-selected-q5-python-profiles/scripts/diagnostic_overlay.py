#!/usr/bin/env python3
"""Pure, exact-source transformations for a private diagnostic wheel only."""
import hashlib

SHARED_SHA = '4e317e6df2402421743a5d58b3733b0e4c82350ce49be763049d8688eba2c8d8'
NATIVE_SHA = '921786c8a8a3f93b35d6f286ea27b5b4d202c7252c91a9feab96d17dc36082cc'
MACRO = b'''macro_rules! fdec315_trace {
    ($($arg:tt)*) => {{ use std::io::Write as _; let _ = writeln!(std::io::stderr(), $($arg)*); }};
}
'''


def once(data, before, after):
    if data.count(before) != 1:
        raise ValueError('diagnostic anchor mismatch')
    return data.replace(before, after, 1)


def shared(data):
    data = data.replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != SHARED_SHA:
        raise ValueError('unexpected shared source')
    data = once(data, b'trait SharedRoute {', MACRO + b'trait SharedRoute {')
    before = b'        let (original, derivative) = before.inputs();\n        let result = if strict {'
    if data.count(before) != 2:
        raise ValueError('diagnostic role anchors differ')
    general_start = b'        fdec315_trace!("FDEC315 role={} general=begin", if first { 0 } else { 1 });\n' + before
    security_start = b'        fdec315_trace!("FDEC315 role=2 security=begin");\n' + before
    data = data.replace(before, general_start, 1)
    index = data.index(before) + len(before)
    data = data[:index] + data[index:].replace(before, security_start, 1)
    before = b'        result.map_err(|error| route_failure(error, control))'
    if data.count(before) != 2:
        raise ValueError('diagnostic result anchors differ')
    general = b'''        match &result {
            Ok(value) => fdec315_trace!("FDEC315 role={} general=ok origin={:?} attempts={}",
                if first { 0 } else { 1 }, value.origin, value.attempts),
            Err(error) => {
                let category = match error {
                    QuantizedRunError::NativeContextLimit => "context",
                    QuantizedRunError::Verification(_) => "verification",
                    QuantizedRunError::Classifier(classifier::ClassifyError::BackendUnavailable) => "backend",
                    QuantizedRunError::Classifier(_) => "classifier",
                };
                fdec315_trace!("FDEC315 role={} general=error category={}", if first { 0 } else { 1 }, category);
            }
        }
''' + before
    security = b'''        let category = match &result {
            Ok(_) => "ok",
            Err(QuantizedRunError::NativeContextLimit) => "context",
            Err(QuantizedRunError::Verification(_)) => "verification",
            Err(QuantizedRunError::Classifier(_)) => "classifier",
        };
        fdec315_trace!("FDEC315 role=2 security={}", category);
''' + before
    data = data.replace(before, general, 1)
    index = data.index(before) + len(before)
    data = data[:index] + data[index:].replace(before, security, 1)
    data = once(data, b'.or_else(|| classifier::compose_selected_general(topics.as_ref(), topics.as_ref()))',
                b'.or_else(|| { fdec315_trace!("FDEC315 compose=fallback-833"); classifier::compose_selected_general(topics.as_ref(), topics.as_ref()) })')
    data = once(data, b'.or_else(|| classifier::compose_selected_general(primary.as_ref(), primary.as_ref()))',
                b'.or_else(|| { fdec315_trace!("FDEC315 compose=fallback-1234"); classifier::compose_selected_general(primary.as_ref(), primary.as_ref()) })')
    for before, marker in ((b'                    let first =\n', b'first'),
                           (b'                        let retry = classify_observed(\n', b'retry'),
                           (b'                        session = match open_observed(\n', b'restore'),
                           (b'                    send_shared(job.response, result, &identity);\n', b'end')):
        indent = before[:len(before) - len(before.lstrip())]
        data = once(data, before, indent + b'fdec315_trace!("FDEC315 phase=' + marker + b'");\n' + before)
    return data


def native(data):
    data = data.replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != NATIVE_SHA:
        raise ValueError('unexpected native source')
    data = once(data, b'impl NativeModel {\n', MACRO + b'impl NativeModel {\n')
    before = b'''        if !match purpose {
            GuardPurpose::EvaluatedGeneral => self.guard_general,
            GuardPurpose::SelectedSecurity => self.guard_security,
        } {
            return Err(InferenceError::BackendUnavailable);
        }'''
    after = before.replace(b'            return Err(', b'''            fdec315_trace!("FDEC315 guard=denied purpose={}",
                if purpose == GuardPurpose::EvaluatedGeneral { "general" } else { "security" });
            return Err(''')
    data = once(data, before, after)
    for before, marker in ((b'            fdec_model_validate_untrusted_span(\n', b'guard-enter'),
                           (b'            fdec_model_tokenize(\n', b'tokenize-enter'),
                           (b'            fdec_model_generate(\n', b'generate-enter'),
                           (b'            fdec_model_security_features(\n', b'security-enter')):
        data = once(data, before, b'            { fdec315_trace!("FDEC315 native=' + marker + b'"); }\n' + before)
    return data
