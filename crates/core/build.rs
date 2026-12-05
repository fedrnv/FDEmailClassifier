use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

#[path = "src/inference/source_integrity.rs"]
mod source_integrity;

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

fn sanitize_git_env(command: &mut Command) {
    command.env("GIT_NO_REPLACE_OBJECTS", "1");
    for name in [
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_COMMON_DIR",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    ] {
        command.env_remove(name);
    }
}

fn git_command(directory: &Path) -> Command {
    let mut command = Command::new("git");
    command
        .args(["-c", "core.fsmonitor=false"])
        .current_dir(directory);
    sanitize_git_env(&mut command);
    command
}

fn command(program: &str, args: &[&str], directory: &Path) -> Vec<u8> {
    assert_eq!(program, "git", "FDEC-022: unexpected source verifier");
    let output = git_command(directory)
        .args(args)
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
    // Git status ignores files marked assume-unchanged or skip-worktree. Such
    // flags would let modified source silently pass the clean-tree check.
    let entries = command("git", &["ls-files", "-v", "-z", "--cached"], source);
    assert!(
        source_integrity::index_flags_safe(&entries),
        "FDEC-022: unsupported upstream index flags"
    );
    let ignored = command(
        "git",
        &[
            "ls-files",
            "--others",
            "--ignored",
            "--exclude-standard",
            "-z",
        ],
        source,
    );
    assert!(
        source_integrity::ignored_files_safe(&ignored),
        "FDEC-022: unexpected ignored source file"
    );
    let tree = command(
        "git",
        &["ls-tree", "-r", "-z", "--full-tree", REVISION],
        source,
    );
    let files =
        source_integrity::tree_files(&tree).expect("FDEC-022: unsupported upstream tree entry");
    let mut input = Vec::new();
    for (path, _) in &files {
        input.extend_from_slice(path);
        input.push(b'\n');
    }
    let mut process = git_command(source)
        .args(["hash-object", "--no-filters", "--stdin-paths"])
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .expect("FDEC-022: unable to hash upstream source");
    let mut stdin = process
        .stdin
        .take()
        .expect("FDEC-022: source hash input unavailable");
    let writer = std::thread::spawn(move || stdin.write_all(&input));
    let output = process
        .wait_with_output()
        .expect("FDEC-022: source hash failed");
    assert!(
        writer
            .join()
            .expect("FDEC-022: source hash writer failed")
            .is_ok()
            && output.status.success(),
        "FDEC-022: unable to hash upstream source"
    );
    assert!(
        source_integrity::object_hashes_match(&files, &output.stdout),
        "FDEC-022: upstream source content changed"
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
    println!("cargo:rerun-if-changed=src/inference/source_integrity.rs");
    if env::var_os("CARGO_FEATURE_LLAMA_CPP").is_none() {
        return;
    }
    let vulkan = env::var_os("CARGO_FEATURE_LLAMA_VULKAN").is_some();
    let avx2 = env::var_os("CARGO_FEATURE_LLAMA_CPP_AVX2").is_some();
    let os = env::var("CARGO_CFG_TARGET_OS").unwrap();
    let arch = env::var("CARGO_CFG_TARGET_ARCH").unwrap();
    assert!(
        !avx2 || (os == "linux" && arch == "x86_64"),
        "FDEC-275: AVX2 backend is supported only on Linux x86-64"
    );
    assert!(
        !vulkan || os == "linux",
        "FDEC-022: Vulkan is supported only on Linux"
    );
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
        .arg(format!(
            "-DFDEC_VULKAN={}",
            if vulkan { "ON" } else { "OFF" }
        ))
        .arg(format!("-DFDEC_AVX2={}", if avx2 { "ON" } else { "OFF" }))
        .arg("-DCMAKE_BUILD_TYPE=Release");
    sanitize_git_env(&mut configure);
    assert!(
        configure
            .status()
            .expect("FDEC-022: cmake unavailable")
            .success(),
        "FDEC-022: native configuration failed"
    );
    let mut build_command = Command::new("cmake");
    build_command.arg("--build").arg(&build).args([
        "--config",
        "Release",
        "--target",
        "fdec_native",
        "--parallel",
        "2",
    ]);
    sanitize_git_env(&mut build_command);
    let status = build_command
        .status()
        .expect("FDEC-022: cmake build unavailable");
    assert!(status.success(), "FDEC-022: native build failed");
    verify_source(&source);
    let windows = env::var("CARGO_CFG_TARGET_OS").unwrap() == "windows";
    let mut names = if windows {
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
    if vulkan {
        names.push("libggml-vulkan.a");
    }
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
    for library in ["fdec_native", "llama", "ggml", "ggml-cpu"] {
        println!("cargo:rustc-link-lib=static={library}");
    }
    if vulkan {
        println!("cargo:rustc-link-lib=static=ggml-vulkan");
    }
    println!("cargo:rustc-link-lib=static=ggml-base");
    if vulkan {
        println!("cargo:rustc-link-lib=dylib=vulkan");
    }
    if windows {
        // ggml's CPU device inspection reads the Windows registry.
        println!("cargo:rustc-link-lib=dylib=advapi32");
    } else {
        println!(
            "cargo:rustc-link-lib=dylib={}",
            if os == "macos" { "c++" } else { "stdc++" }
        );
    }
}
