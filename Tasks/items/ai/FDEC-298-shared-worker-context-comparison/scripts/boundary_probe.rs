
#[test]
#[ignore = "requires the random-weight technical Qwen model"]
fn fdec298_context_boundaries() {
    use sha2::{Digest, Sha256};
    let path = std::path::PathBuf::from(std::env::var_os("FDEC_TEST_GGUF").unwrap());
    let bytes = std::fs::read(&path).unwrap();
    assert_eq!(format!("{:x}", Sha256::digest(&bytes)),
        "734871f491aba7ecfe6454e53a31680db70a62b18b267c110649f54dca11cae6");
    drop(bytes);
    let mut reference = load(&fixture(&path), Configuration { context_tokens: 2048, ..Configuration::default() }).unwrap();
    let mut smaller = load(&fixture(&path), Configuration { context_tokens: 1280, ..Configuration::default() }).unwrap();
    let input = |reference: &mut Box<dyn Model>, target: usize| -> String {
        (target.saturating_sub(8)..=target+8).find_map(|count| {
            let value = "alpha ".repeat(count);
            (reference.tokenize(&value).ok()?.len() == target).then_some(value)
        }).expect("technical input at exact token boundary")
    };
    let at_reserve = input(&mut reference, 768);
    let over_reserve = input(&mut reference, 769);
    let at_context = input(&mut reference, 1280);
    let over_context = input(&mut reference, 1281);
    assert_eq!(smaller.tokenize(&at_reserve).unwrap().len(), 768);
    assert_eq!(smaller.tokenize(&over_reserve).unwrap().len(), 769);
    assert_eq!(smaller.tokenize(&at_context).unwrap().len(), 1280);
    assert!(matches!(smaller.tokenize(&over_context), Err(InferenceError::ContextLimit)));
    assert!(smaller.generate_checked(&at_reserve, 512).is_ok());
    assert!(matches!(smaller.generate_checked(&over_reserve, 512), Err(InferenceError::ContextLimit)));
}
