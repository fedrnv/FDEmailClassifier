//! Shared parser for the pinned upstream checkout's tracked-file flags.

/// A normal stage-zero tracked file is reported as `H `. Lowercase flags mean
/// assume-unchanged, `S` means skip-worktree, and other states are rejected.
pub(crate) fn index_flags_safe(entries: &[u8]) -> bool {
    let Some(body) = entries.strip_suffix(&[0]) else {
        return false;
    };
    !body.is_empty()
        && body
            .split(|byte| *byte == 0)
            .all(|entry| entry.len() > 2 && entry.starts_with(b"H "))
}

/// Parse a NUL-delimited tree without admitting links, submodules or paths
/// that could change the line-oriented input to `git hash-object`.
pub(crate) fn tree_files(tree: &[u8]) -> Option<Vec<(&[u8], &[u8])>> {
    let body = tree.strip_suffix(&[0])?;
    if body.is_empty() {
        return None;
    }
    let mut files = Vec::new();
    for entry in body.split(|byte| *byte == 0) {
        let separator = entry.iter().position(|byte| *byte == b'\t')?;
        let (header, path_with_tab) = entry.split_at(separator);
        let path = &path_with_tab[1..];
        let mut fields = header.split(|byte| *byte == b' ');
        let mode = fields.next()?;
        let kind = fields.next()?;
        let hash = fields.next()?;
        if fields.next().is_some()
            || (mode != b"100644" && mode != b"100755")
            || kind != b"blob"
            || hash.len() != 40
            || !hash.iter().all(u8::is_ascii_hexdigit)
            || path.is_empty()
            || path[0] == b'"'
            || path.iter().any(|byte| *byte == b'\n' || *byte == b'\r')
        {
            return None;
        }
        files.push((path, hash));
    }
    Some(files)
}

/// Require one exact raw-blob hash per pinned tree entry, in the same order.
pub(crate) fn object_hashes_match(files: &[(&[u8], &[u8])], output: &[u8]) -> bool {
    let Some(body) = output.strip_suffix(b"\n") else {
        return false;
    };
    let observed: Vec<_> = body.split(|byte| *byte == b'\n').collect();
    !files.is_empty()
        && observed.len() == files.len()
        && observed
            .iter()
            .zip(files)
            .all(|(hash, (_, expected))| *hash == *expected)
}

/// Python conversion caches do not participate in the selected native build.
/// Other ignored files are rejected because CMake may discover source by glob.
pub(crate) fn ignored_files_safe(entries: &[u8]) -> bool {
    if entries.is_empty() {
        return true;
    }
    let Some(body) = entries.strip_suffix(&[0]) else {
        return false;
    };
    body.split(|byte| *byte == 0).all(|path| {
        (path.starts_with(b"conversion/__pycache__/")
            || path.starts_with(b"gguf-py/gguf/__pycache__/"))
            && path.ends_with(b".pyc")
    })
}

#[cfg(test)]
mod tests {
    use super::{ignored_files_safe, index_flags_safe, object_hashes_match, tree_files};

    #[test]
    fn source_index_flags_fail_closed() {
        assert!(index_flags_safe(b"H LICENSE\0H src/example.cpp\0"));
        assert!(!index_flags_safe(b"H LICENSE\0h src/example.cpp\0"));
        assert!(!index_flags_safe(b"H LICENSE\0S src/example.cpp\0"));
        assert!(!index_flags_safe(b"H LICENSE"));
        assert!(!index_flags_safe(b"H \0"));
        assert!(!index_flags_safe(b"H LICENSE\0\0"));
        assert!(!index_flags_safe(b""));
    }

    #[test]
    fn source_tree_and_ignored_files_fail_closed() {
        let valid = b"100644 blob 0123456789012345678901234567890123456789\tLICENSE\0";
        let files = tree_files(valid).unwrap();
        assert_eq!(files.len(), 1);
        assert!(object_hashes_match(
            &files,
            b"0123456789012345678901234567890123456789\n"
        ));
        assert!(!object_hashes_match(
            &files,
            b"1123456789012345678901234567890123456789\n"
        ));
        assert!(!object_hashes_match(
            &files,
            b"0123456789012345678901234567890123456789"
        ));
        assert!(!object_hashes_match(
            &files,
            b"0123456789012345678901234567890123456789\n\n"
        ));
        assert!(
            tree_files(b"120000 blob 0123456789012345678901234567890123456789\tlink\0").is_none()
        );
        assert!(
            tree_files(b"100644 blob 0123456789012345678901234567890123456789\tbad\nname\0")
                .is_none()
        );
        assert!(
            tree_files(b"100644 blob 0123456789012345678901234567890123456789\tLICENSE").is_none()
        );
        assert!(ignored_files_safe(b""));
        assert!(ignored_files_safe(b"conversion/__pycache__/x.pyc\0"));
        assert!(!ignored_files_safe(b"src/models/injected.cpp\0"));
        assert!(!ignored_files_safe(b"conversion/__pycache__/x.pyc"));
    }
}
