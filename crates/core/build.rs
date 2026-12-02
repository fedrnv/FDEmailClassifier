use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;

const REVISION: &str = "29b52d398b294509746ec0a3f28948a3107c0213";

fn build_tool_path(path: PathBuf) -> PathBuf {
    #[cfg(windows)]
    {
        // `canonicalize` returns a verbatim path; MSBuild cannot compile a
        // CMake source written as `//?/C:/...`. Preserve the verified absolute
        // local path while removing only this local-drive prefix.
        let value = path.to_string_lossy();
        if let Some(local) = value.strip_prefix(r"\\?\")
            && local.as_bytes().get(1) == Some(&b':')
        {
            return PathBuf::from(local);
        }
    }
    path
}

fn command(program: &str, args: &[&str], directory: &Path) -> Vec<u8> {
    let output = Command::new(program)
        .args(args)
        .current_dir(directory)
        .output()
        .unwrap_or_else(|_| panic!("FDEC-022: unable to run {program}"));
    assert!(output.status.success(), "FDEC-022: {program} failed");
    output.stdout
}

fn verify_source(source: &Path) {
    let head = command("git", &["rev-parse", "HEAD"], source);
    assert_eq!(
        String::from_utf8_lossy(&head).trim(),
        REVISION,
        "FDEC-022: wrong upstream revision"
    );
    let changes = command(
        "git",
        &["status", "--porcelain", "--untracked-files=normal"],
        source,
    );
    assert!(
        changes.is_empty(),
        "FDEC-022: upstream checkout is not clean"
    );
    let expected = command("git", &["show", &format!("{REVISION}:LICENSE")], source);
    assert_eq!(
        fs::read(source.join("LICENSE")).expect("FDEC-022: missing license"),
        expected,
        "FDEC-022: upstream license changed"
    );
}

fn find_libraries(directory: &Path, names: &[&str], found: &mut BTreeSet<PathBuf>) {
    for entry in fs::read_dir(directory).expect("FDEC-022: unreadable build directory") {
        let entry = entry.expect("FDEC-022: unreadable build entry");
        let path = entry.path();
        let kind = entry.file_type().expect("FDEC-022: unreadable build type");
        if kind.is_dir() {
            find_libraries(&path, names, found);
        } else if kind.is_file() && names.iter().any(|name| entry.file_name() == *name) {
            found.insert(directory.to_path_buf());
        }
    }
}

fn main() {
    println!("cargo:rerun-if-env-changed=FDEC_LLAMA_CPP_DIR");
    println!("cargo:rerun-if-changed=src/inference/native/CMakeLists.txt");
    println!("cargo:rerun-if-changed=src/inference/native/shim.cpp");
    if env::var_os("CARGO_FEATURE_LLAMA_CPP").is_none() {
        return;
    }
    let source = PathBuf::from(
        env::var_os("FDEC_LLAMA_CPP_DIR")
            .expect("FDEC-022: set FDEC_LLAMA_CPP_DIR to the clean pinned llama.cpp checkout"),
    );
    let source =
        build_tool_path(fs::canonicalize(source).expect("FDEC-022: invalid source directory"));
    verify_source(&source);
    let crate_root = PathBuf::from(env::var_os("CARGO_MANIFEST_DIR").unwrap());
    let build = PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("fdec-native-build");
    let native = crate_root.join("src/inference/native");
    let mut configure = Command::new("cmake");
    configure
        .arg("-S")
        .arg(&native)
        .arg("-B")
        .arg(&build)
        .arg(format!("-DFDEC_LLAMA_SOURCE={}", source.display()))
        .arg("-DCMAKE_BUILD_TYPE=Release");
    assert!(
        configure
            .status()
            .expect("FDEC-022: cmake unavailable")
            .success(),
        "FDEC-022: native configuration failed"
    );
    let status = Command::new("cmake")
        .arg("--build")
        .arg(&build)
        .args([
            "--config",
            "Release",
            "--target",
            "fdec_native",
            "--parallel",
            "2",
        ])
        .status()
        .expect("FDEC-022: cmake build unavailable");
    assert!(status.success(), "FDEC-022: native build failed");
    verify_source(&source);
    let windows = env::var("CARGO_CFG_TARGET_OS").unwrap() == "windows";
    let names = if windows {
        vec![
            "fdec_native.lib",
            "llama.lib",
            "ggml.lib",
            "ggml-cpu.lib",
            "ggml-base.lib",
        ]
    } else {
        vec![
            "libfdec_native.a",
            "libllama.a",
            "libggml.a",
            "libggml-cpu.a",
            "libggml-base.a",
        ]
    };
    let mut directories = BTreeSet::new();
    find_libraries(&build, &names, &mut directories);
    for name in &names {
        assert!(
            directories.iter().any(|dir| dir.join(name).is_file()),
            "FDEC-022: missing native library {name}"
        );
    }
    for dir in directories {
        println!("cargo:rustc-link-search=native={}", dir.display());
    }
    for library in ["fdec_native", "llama", "ggml", "ggml-cpu", "ggml-base"] {
        println!("cargo:rustc-link-lib=static={library}");
    }
    if windows {
        // ggml's CPU device inspection reads the Windows registry.
        println!("cargo:rustc-link-lib=dylib=advapi32");
    } else {
        let os = env::var("CARGO_CFG_TARGET_OS").unwrap();
        println!(
            "cargo:rustc-link-lib=dylib={}",
            if os == "macos" { "c++" } else { "stdc++" }
        );
    }
}
