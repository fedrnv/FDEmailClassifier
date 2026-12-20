mod manifest;

use std::env;
use std::ffi::OsString;
use std::fs::{self, File};
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::ExitCode;

use ed25519_dalek::{Signature, Signer, SigningKey, VerifyingKey};
use zeroize::Zeroizing;

use manifest::{Compatibility, Result, regular_file};

const USAGE: &str = "\
fdec-release-manifest sign   MANIFEST ASSET_DIR SEED_FILE NEW_SIGNATURE PLATFORM ABI MODEL_FORMAT
fdec-release-manifest verify MANIFEST ASSET_DIR TRUSTED_PUBLIC_KEY SIGNATURE PLATFORM ABI MODEL_FORMAT";
const DOMAIN: &[u8] = b"fdec-artifact-manifest/v1\0";
const MAX_MANIFEST_BYTES: u64 = 1_048_576;

fn main() -> ExitCode {
    match run(&env::args_os().skip(1).collect::<Vec<_>>()) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("fdec-release-manifest: {error}");
            ExitCode::FAILURE
        }
    }
}

fn run(args: &[OsString]) -> Result<()> {
    if matches!(args, [help] if help == "--help" || help == "-h") {
        println!("{USAGE}");
        return Ok(());
    }
    let [
        mode,
        manifest,
        root,
        key,
        signature,
        platform,
        abi,
        model_format,
    ] = args
    else {
        return Err(USAGE.into());
    };
    let compatibility = Compatibility {
        platform: platform.to_str().ok_or("platform must be UTF-8")?,
        abi: abi.to_str().ok_or("ABI must be UTF-8")?,
        model_format: model_format.to_str().ok_or("model format must be UTF-8")?,
    };
    let mode = mode.to_str();
    if !matches!(mode, Some("sign" | "verify")) {
        return Err(USAGE.into());
    }

    let mut payload = DOMAIN.to_vec();
    regular_file(Path::new(manifest))?
        .take(MAX_MANIFEST_BYTES + 1)
        .read_to_end(&mut payload)?;
    if (payload.len() - DOMAIN.len()) as u64 > MAX_MANIFEST_BYTES {
        return Err("manifest is larger than 1 MiB".into());
    }
    let manifest = &payload[DOMAIN.len()..];
    let root = Path::new(root);
    let key = Path::new(key);
    let signature = Path::new(signature);

    if mode == Some("sign") {
        manifest::validate(manifest, root, compatibility)?;
        let mut seed = Zeroizing::new([0; 32]);
        read_exact_file(key, seed.as_mut())?;
        let signing_key = SigningKey::from_bytes(&seed);
        let signed = signing_key.try_sign(&payload)?;
        install_signature(signature, &signed.to_bytes())?;
    } else {
        let mut public = [0; 32];
        read_exact_file(key, &mut public)?;
        let trusted_key = VerifyingKey::from_bytes(&public)?;
        let mut detached = [0; 64];
        read_exact_file(signature, &mut detached)?;
        trusted_key
            .verify_strict(&payload, &Signature::from_bytes(&detached))
            .map_err(|_| "manifest signature verification failed")?;
        manifest::validate(manifest, root, compatibility)?;
    }
    Ok(())
}

fn read_exact_file(path: &Path, bytes: &mut [u8]) -> Result<()> {
    let mut file = regular_file(path)?;
    file.read_exact(bytes)?;
    if file.read(&mut [0])? != 0 {
        return Err(format!("incorrect input length: {}", path.display()).into());
    }
    Ok(())
}

fn install_signature(output: &Path, signature: &[u8; 64]) -> Result<()> {
    let name = output.file_name().ok_or("invalid signature output path")?;
    let mut temp_name = name.to_os_string();
    temp_name.push(format!(".{}.tmp", std::process::id()));
    let temp_path = output.with_file_name(temp_name);
    let mut file = File::create_new(&temp_path)?;
    let temp = TemporaryFile(temp_path);
    // Close the temporary file before rollback or linking, including on Windows.
    let written = file.write_all(signature).and_then(|()| file.sync_all());
    drop(file);
    written?;
    // Linking a complete file publishes it atomically, with no overwrite.
    fs::hard_link(&temp.0, output)?;
    Ok(())
}

struct TemporaryFile(PathBuf);

impl Drop for TemporaryFile {
    fn drop(&mut self) {
        let _ = fs::remove_file(&self.0);
    }
}
