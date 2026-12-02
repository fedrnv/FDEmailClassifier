//! Tokenize HTML as inert data. No DOM, script, resource or network execution.
use super::{EmailError, MAX_DECODED_BYTES};
use html5ever::tendril::StrTendril;
use html5ever::tokenizer::{
    BufferQueue, TagKind, Token, TokenSink, TokenSinkResult, Tokenizer, states::RawKind,
};
use std::cell::RefCell;

const MAX_HIDDEN_DEPTH: usize = 64;

#[derive(Default)]
struct State {
    text: String,
    hidden: Vec<String>,
    invalid: bool,
}

struct Sink(RefCell<State>);

impl TokenSink for Sink {
    type Handle = ();

    fn process_token(&self, token: Token, _line: u64) -> TokenSinkResult<()> {
        let mut state = self.0.borrow_mut();
        if state.invalid {
            return TokenSinkResult::Continue;
        }
        match token {
            Token::CharacterTokens(text) if state.hidden.is_empty() => {
                if state
                    .text
                    .len()
                    .checked_add(text.len())
                    .is_none_or(|n| n > MAX_DECODED_BYTES)
                {
                    state.invalid = true;
                } else {
                    state.text.push_str(&text);
                }
            }
            Token::NullCharacterToken if state.hidden.is_empty() => state.invalid = true,
            Token::TagToken(tag) => {
                let name = tag.name.as_ref();
                match tag.kind {
                    TagKind::StartTag => {
                        if matches!(
                            name,
                            "head" | "style" | "script" | "iframe" | "object" | "template"
                        ) {
                            if state.hidden.len() >= MAX_HIDDEN_DEPTH {
                                state.invalid = true;
                                return TokenSinkResult::Continue;
                            }
                            state.hidden.push(name.to_owned());
                            return match name {
                                "script" => TokenSinkResult::RawData(RawKind::ScriptData),
                                "style" | "iframe" => TokenSinkResult::RawData(RawKind::Rawtext),
                                _ => TokenSinkResult::Continue,
                            };
                        }
                        if state.hidden.is_empty()
                            && matches!(
                                name,
                                "p" | "div" | "br" | "li" | "tr" | "hr" | "h1" | "h2" | "h3"
                            )
                        {
                            state.text.push(' ');
                        }
                    }
                    TagKind::EndTag => {
                        if state.hidden.last().is_some_and(|last| last == name) {
                            state.hidden.pop();
                        }
                        if state.hidden.is_empty() {
                            state.text.push(' ');
                        }
                    }
                }
                if state.text.len() > MAX_DECODED_BYTES {
                    state.invalid = true;
                }
            }
            _ => {}
        }
        TokenSinkResult::Continue
    }
}

pub(super) fn to_text(input: &str) -> Result<String, EmailError> {
    if input.len() > MAX_DECODED_BYTES {
        return Err(EmailError::InputTooLarge);
    }
    let queue = BufferQueue::default();
    queue.push_back(StrTendril::from(input));
    let tokenizer = Tokenizer::new(Sink(RefCell::new(State::default())), Default::default());
    let _ = tokenizer.feed(&queue);
    tokenizer.end();
    let state = tokenizer.sink.0.into_inner();
    if state.invalid {
        Err(EmailError::InvalidText)
    } else {
        Ok(state.text)
    }
}
