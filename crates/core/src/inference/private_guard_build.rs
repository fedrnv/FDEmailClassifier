//! Strict parser for an optional, operator-provisioned build-time guard list.

const MAX_BYTES: usize = 4096;
const MAX_ENTRIES: usize = 16;
const HEADER: &str = "fdec-private-guard/v1";

#[derive(Debug, PartialEq, Eq)]
pub(crate) struct Entry {
    pub(crate) digest: String,
    pub(crate) general: bool,
    pub(crate) security: bool,
}

pub(crate) fn parse(bytes: &[u8]) -> Result<Vec<Entry>, &'static str> {
    if bytes.is_empty() || bytes.len() > MAX_BYTES {
        return Err("invalid private guard list size");
    }
    let text = std::str::from_utf8(bytes).map_err(|_| "invalid private guard list encoding")?;
    let mut lines = text.lines();
    if lines.next() != Some(HEADER) {
        return Err("invalid private guard list header");
    }
    let mut entries: Vec<Entry> = Vec::new();
    for line in lines {
        let (role, digest) = line.split_once(' ').ok_or("invalid private guard entry")?;
        let (general, security) = match role {
            "general" => (true, false),
            "security" => (false, true),
            _ => return Err("invalid private guard role"),
        };
        if digest.len() != 64
            || !digest
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
            || digest.bytes().all(|b| b == b'0')
            || entries.iter().any(|entry| entry.digest == digest)
            || entries.len() == MAX_ENTRIES
        {
            return Err("invalid private guard identity");
        }
        entries.push(Entry {
            digest: digest.to_owned(),
            general,
            security,
        });
    }
    if entries.is_empty() {
        return Err("empty private guard list");
    }
    Ok(entries)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_exact_bounded_role_identities() {
        let text = format!(
            "{HEADER}\ngeneral {}\nsecurity {}\n",
            "1".repeat(64),
            "a".repeat(64)
        );
        let entries = parse(text.as_bytes()).unwrap();
        assert_eq!(entries.len(), 2);
        assert!(entries[0].general && !entries[0].security);
        assert!(!entries[1].general && entries[1].security);
    }

    #[test]
    fn rejects_malformed_ambiguous_and_empty_lists() {
        let one = "1".repeat(64);
        let invalid = [
            String::new(),
            format!("{HEADER}\n"),
            format!("wrong\ngeneral {one}\n"),
            format!("{HEADER}\nother {one}\n"),
            format!("{HEADER}\ngeneral {}\n", "A".repeat(64)),
            format!("{HEADER}\ngeneral {}\n", "0".repeat(64)),
            format!("{HEADER}\ngeneral {one} \n"),
            format!("{HEADER}\ngeneral {one}\nsecurity {one}\n"),
            format!("{HEADER}\ngeneral {one}\n\n"),
            format!("{HEADER}\ngeneral {}\n", "1".repeat(MAX_BYTES)),
        ];
        for value in invalid {
            assert!(parse(value.as_bytes()).is_err());
        }
        assert!(parse(&[0xff]).is_err());
        let too_many = format!(
            "{HEADER}\n{}",
            (1..=MAX_ENTRIES + 1)
                .map(|n| format!("general {n:064x}\n"))
                .collect::<String>()
        );
        assert!(parse(too_many.as_bytes()).is_err());
    }
}
