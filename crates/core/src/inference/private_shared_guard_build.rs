//! Strict build-time parser for independent private shared guard tuples.

const HEADER: &str = "fdec-private-shared-guard/v1";
const MAX_BYTES: usize = 4096;
const MAX_ENTRIES: usize = 16;

#[derive(Debug, PartialEq, Eq)]
pub(crate) struct Entry {
    pub(crate) base: String,
    pub(crate) adapter: Option<String>,
    pub(crate) role: u8,
}

fn digest(text: &str) -> bool {
    text.len() == 64
        && text
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        && text.bytes().any(|b| b != b'0')
}

pub(crate) fn parse(bytes: &[u8]) -> Result<Vec<Entry>, &'static str> {
    if bytes.is_empty() || bytes.len() > MAX_BYTES {
        return Err("invalid shared guard size");
    }
    let text = std::str::from_utf8(bytes).map_err(|_| "invalid shared guard encoding")?;
    let mut lines = text.lines();
    if lines.next() != Some(HEADER) {
        return Err("invalid shared guard header");
    }
    let mut entries: Vec<Entry> = Vec::new();
    for line in lines {
        let fields: Vec<_> = line.split(' ').collect();
        if fields.len() != 3 || !digest(fields[1]) || entries.len() == MAX_ENTRIES {
            return Err("invalid shared guard entry");
        }
        let (role, adapter) = match fields[0] {
            "general-833" if digest(fields[2]) && fields[1] != fields[2] => (0, Some(fields[2])),
            "general-1234" if digest(fields[2]) && fields[1] != fields[2] => (1, Some(fields[2])),
            "security" if fields[2] == "-" => (2, None),
            _ => return Err("invalid shared guard role"),
        };
        if entries
            .iter()
            .any(|e| e.base == fields[1] && e.adapter.as_deref() == adapter)
        {
            return Err("duplicate or ambiguous shared guard tuple");
        }
        entries.push(Entry {
            base: fields[1].to_owned(),
            adapter: adapter.map(str::to_owned),
            role,
        });
    }
    if entries.is_empty() {
        return Err("empty shared guard list");
    }
    Ok(entries)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shared_guard_accepts_only_explicit_exact_tuples() {
        let (base, a, b) = ("1".repeat(64), "2".repeat(64), "3".repeat(64));
        let text = format!(
            "{HEADER}\ngeneral-833 {base} {a}\ngeneral-1234 {base} {b}\nsecurity {base} -\n"
        );
        let entries = parse(text.as_bytes()).unwrap();
        assert_eq!(
            entries.iter().map(|e| e.role).collect::<Vec<_>>(),
            [0, 1, 2]
        );
        assert_eq!(entries[0].adapter.as_deref(), Some(a.as_str()));
        assert!(entries[2].adapter.is_none());
    }

    #[test]
    fn shared_guard_rejects_bad_roles_ambiguity_and_unsafe_digests() {
        let (base, adapter) = ("1".repeat(64), "2".repeat(64));
        let invalid = [
            String::new(),
            format!("{HEADER}\n"),
            format!("wrong\nsecurity {base} -\n"),
            format!("{HEADER}\ngeneral {base} {adapter}\n"),
            format!("{HEADER}\nsecurity {base} {adapter}\n"),
            format!("{HEADER}\ngeneral-833 {base} -\n"),
            format!("{HEADER}\ngeneral-833 {base} {base}\n"),
            format!("{HEADER}\nsecurity {} -\n", "0".repeat(64)),
            format!("{HEADER}\nsecurity {} -\n", "A".repeat(64)),
            format!("{HEADER}\nsecurity {base} - \n"),
            format!("{HEADER}\nsecurity {base} -\nsecurity {base} -\n"),
            format!("{HEADER}\ngeneral-833 {base} {adapter}\ngeneral-1234 {base} {adapter}\n"),
            format!("{HEADER}\nsecurity {base} -\n\n"),
        ];
        for value in invalid {
            assert!(parse(value.as_bytes()).is_err());
        }
        assert!(parse(&[0xff]).is_err());
        let many = format!(
            "{HEADER}\n{}",
            (1..=MAX_ENTRIES + 1)
                .map(|n| format!("security {n:064x} -\n"))
                .collect::<String>()
        );
        assert!(parse(many.as_bytes()).is_err());
    }
}
