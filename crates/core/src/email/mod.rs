//! Bounded, offline normalization of untrusted email for classification.
//!
//! Returned text is untrusted and must be escaped by the prompt layer.
//! Attachment and nested-message contents are never returned or executed.

use mail_parser::{MessageParser, MessagePart, PartFlags, PartKind};
use std::fmt;
use unicode_normalization::UnicodeNormalization;

mod visible_html;

const MAX_RAW_BYTES: usize = 2_000_000;
const MAX_SUBJECT_CHARS: usize = 4_096;
const MAX_BODY_CHARS: usize = 200_000;
const MAX_PARTS: usize = 100;
const MAX_DEPTH: usize = 20;
const MAX_DECODED_BYTES: usize = 8_000_000;
const MAX_RAW_LINES: usize = 50_000;
const MAX_HEADERS: usize = 1_000;

#[derive(Clone, Copy)]
pub struct Limits {
    pub raw_bytes: usize,
    pub subject_chars: usize,
    pub body_chars: usize,
    pub mime_parts: usize,
    pub mime_depth: usize,
}

impl Default for Limits {
    fn default() -> Self {
        Self {
            raw_bytes: MAX_RAW_BYTES,
            subject_chars: MAX_SUBJECT_CHARS,
            body_chars: MAX_BODY_CHARS,
            mime_parts: MAX_PARTS,
            mime_depth: MAX_DEPTH,
        }
    }
}

impl Limits {
    fn validate(self) -> Result<(), EmailError> {
        if !(1..=MAX_RAW_BYTES).contains(&self.raw_bytes)
            || !(1..=MAX_SUBJECT_CHARS).contains(&self.subject_chars)
            || !(1..=MAX_BODY_CHARS).contains(&self.body_chars)
            || !(1..=MAX_PARTS).contains(&self.mime_parts)
            || !(1..=MAX_DEPTH).contains(&self.mime_depth)
        {
            return Err(EmailError::InvalidLimits);
        }
        Ok(())
    }
}

/// Static error codes never contain message content, addresses or paths.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum EmailError {
    InvalidLimits,
    EmptyInput,
    InputTooLarge,
    MalformedMime,
    AmbiguousHeader,
    InvalidEncoding,
    InvalidText,
    StructureLimit,
    EmptyBody,
}

impl fmt::Display for EmailError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(match self {
            Self::InvalidLimits => "invalid email limits",
            Self::EmptyInput => "empty email input",
            Self::InputTooLarge => "email input exceeds size limit",
            Self::MalformedMime => "malformed email MIME",
            Self::AmbiguousHeader => "ambiguous email header",
            Self::InvalidEncoding => "invalid email encoding",
            Self::InvalidText => "invalid email text",
            Self::StructureLimit => "email structure exceeds limit",
            Self::EmptyBody => "email body is empty",
        })
    }
}
impl std::error::Error for EmailError {}

#[derive(Clone, Copy, Eq, PartialEq)]
pub enum BodyFormat {
    Plain,
    Html,
}

/// No Debug or serialization implementation is provided: contents are private.
pub struct PreparedEmail {
    subject: String,
    body: String,
    subject_truncated: bool,
    body_truncated: bool,
}

impl PreparedEmail {
    pub fn subject(&self) -> &str {
        &self.subject
    }
    pub fn body(&self) -> &str {
        &self.body
    }
    pub fn subject_truncated(&self) -> bool {
        self.subject_truncated
    }
    pub fn body_truncated(&self) -> bool {
        self.body_truncated
    }
}

/// Normalize already-decoded fields; HTML is interpreted only when explicit.
pub fn from_fields(
    subject: &str,
    body: &str,
    format: BodyFormat,
    limits: Limits,
) -> Result<PreparedEmail, EmailError> {
    limits.validate()?;
    if subject
        .len()
        .checked_add(body.len())
        .is_none_or(|size| size > limits.raw_bytes)
    {
        return Err(EmailError::InputTooLarge);
    }
    let body = match format {
        BodyFormat::Plain => body.to_owned(),
        BodyFormat::Html => visible_html::to_text(body)?,
    };
    finish(subject, &body, limits)
}

/// Parse RFC 5322/MIME using bounded nesting and part counts; no network access.
pub fn from_mime(raw: &[u8], limits: Limits) -> Result<PreparedEmail, EmailError> {
    limits.validate()?;
    if raw.is_empty() {
        return Err(EmailError::EmptyInput);
    }
    if raw.len() > limits.raw_bytes {
        return Err(EmailError::InputTooLarge);
    }
    if raw
        .iter()
        .filter(|byte| **byte == b'\n')
        .take(MAX_RAW_LINES + 1)
        .count()
        > MAX_RAW_LINES
    {
        return Err(EmailError::StructureLimit);
    }
    let message = MessageParser::default()
        .max_depth(limits.mime_depth)
        .max_parts(limits.mime_parts)
        .max_encoded_nesting(0)
        .parse(raw)
        .ok_or(EmailError::MalformedMime)?;
    if message.header_count() > MAX_HEADERS {
        return Err(EmailError::StructureLimit);
    }
    if message
        .parts()
        .any(|part| part.flags().contains(PartFlags::LIMIT_REACHED))
    {
        return Err(EmailError::StructureLimit);
    }
    let subject_count = message.headers().all("Subject").count();
    if subject_count > 1 {
        return Err(EmailError::AmbiguousHeader);
    }
    let subject = match (subject_count, message.subject()) {
        (0, _) => "",
        (_, Some(subject)) => subject,
        _ => return Err(EmailError::InvalidEncoding),
    };
    let fragments = extract(message.root_part(), 1, limits)?;
    let mut body = String::new();
    for fragment in fragments {
        if body
            .len()
            .checked_add(fragment.text.len())
            .and_then(|n| n.checked_add(1))
            .is_none_or(|n| n > MAX_DECODED_BYTES)
        {
            return Err(EmailError::InputTooLarge);
        }
        if !body.is_empty() {
            body.push(' ');
        }
        body.push_str(&fragment.text);
    }
    finish(subject, &body, limits)
}

#[derive(Clone, Copy, Eq, PartialEq)]
enum TextKind {
    Plain,
    Html,
}
struct Fragment {
    kind: TextKind,
    text: String,
}

fn extract(
    part: MessagePart<'_>,
    depth: usize,
    limits: Limits,
) -> Result<Vec<Fragment>, EmailError> {
    if depth > limits.mime_depth {
        return Err(EmailError::StructureLimit);
    }
    for name in [
        "Content-Type",
        "Content-Disposition",
        "Content-Transfer-Encoding",
    ] {
        if part.headers().all(name).count() > 1 {
            return Err(EmailError::AmbiguousHeader);
        }
    }
    if part.flags().contains(PartFlags::LIMIT_REACHED) {
        return Err(EmailError::StructureLimit);
    }
    let content_type = part.content_type();
    if let Some(value) = content_type {
        for name in ["charset", "boundary"] {
            if value.attributes().filter(|(key, _)| *key == name).count() > 1 {
                return Err(EmailError::AmbiguousHeader);
            }
        }
    }
    if part
        .content_disposition()
        .is_some_and(|value| value.is_attachment())
        || part.attachment_name().is_some()
        || content_type.is_some_and(|value| value.ctype().eq_ignore_ascii_case("message"))
    {
        return Ok(Vec::new());
    }
    if part.has_problems() {
        return Err(EmailError::MalformedMime);
    }
    if part.is_multipart() {
        let is_alternative = content_type
            .and_then(|value| value.subtype())
            .is_some_and(|value| value.eq_ignore_ascii_case("alternative"));
        let mut children = Vec::new();
        for child in part.children() {
            children.push(extract(child, depth + 1, limits)?);
        }
        if is_alternative {
            for kind in [TextKind::Plain, TextKind::Html] {
                if let Some(index) = children
                    .iter()
                    .position(|child| child.iter().any(|fragment| fragment.kind == kind))
                {
                    return Ok(children
                        .swap_remove(index)
                        .into_iter()
                        .filter(|fragment| fragment.kind == kind)
                        .collect());
                }
            }
            return Ok(Vec::new());
        }
        return Ok(children.into_iter().flatten().collect());
    }
    let kind = match part.kind() {
        PartKind::Text
            if content_type.is_none_or(|value| {
                value.ctype().eq_ignore_ascii_case("text")
                    && value
                        .subtype()
                        .is_some_and(|sub| sub.eq_ignore_ascii_case("plain"))
            }) =>
        {
            TextKind::Plain
        }
        PartKind::Html => TextKind::Html,
        _ => return Ok(Vec::new()),
    };
    if content_type
        .and_then(|value| value.attribute("charset"))
        .is_none()
    {
        let (bytes, problems) = part.decoded_checked();
        if !problems.is_empty() || !bytes.is_ascii() {
            return Err(EmailError::InvalidEncoding);
        }
    }
    let (text, problems) = part.text_checked().ok_or(EmailError::InvalidEncoding)?;
    if !problems.is_empty() {
        return Err(EmailError::InvalidEncoding);
    }
    if text.len() > MAX_DECODED_BYTES {
        return Err(EmailError::InputTooLarge);
    }
    let text = if kind == TextKind::Html {
        visible_html::to_text(&text)?
    } else {
        text.into_owned()
    };
    Ok(vec![Fragment { kind, text }])
}

fn finish(subject: &str, body: &str, limits: Limits) -> Result<PreparedEmail, EmailError> {
    let (subject, subject_truncated) = normalize(subject, limits.subject_chars)?;
    let (body, body_truncated) = normalize(body, limits.body_chars)?;
    if body.is_empty() {
        return Err(EmailError::EmptyBody);
    }
    Ok(PreparedEmail {
        subject,
        body,
        subject_truncated,
        body_truncated,
    })
}

fn normalize(input: &str, limit: usize) -> Result<(String, bool), EmailError> {
    if input
        .chars()
        .any(|ch| (ch < ' ' && !matches!(ch, '\r' | '\n' | '\t')) || ch == '\u{fffd}')
    {
        return Err(EmailError::InvalidText);
    }
    let mut result = String::new();
    let mut pending_space = false;
    let mut count = 0usize;
    let mut truncated = false;
    for ch in input.nfc() {
        if ch.is_whitespace() {
            pending_space = !result.is_empty();
            continue;
        }
        if truncated || count + 1 + usize::from(pending_space) > limit {
            truncated = true;
            continue;
        }
        if pending_space {
            result.push(' ');
            count += 1;
        }
        result.push(ch);
        count += 1;
        pending_space = false;
    }
    Ok((result, truncated))
}

#[cfg(test)]
mod tests;
