use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

#[cfg(target_os = "linux")]
#[path = "src/inference/private_guard_build.rs"]
mod private_guard_build;
#[cfg(target_os = "linux")]
#[path = "src/inference/private_shared_guard_build.rs"]
mod private_shared_guard_build;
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

#[cfg(target_os = "linux")]
fn private_effective_uid() -> u32 {
    let status =
        fs::read_to_string("/proc/self/status").expect("private build identity unavailable");
    status
        .lines()
        .find(|line| line.starts_with("Uid:"))
        .and_then(|line| line.split_whitespace().nth(2))
        .and_then(|value| value.parse().ok())
        .expect("private build identity unavailable")
}

#[cfg(target_os = "linux")]
fn private_directory_chain(path: &Path, uid: u32) {
    use std::os::unix::fs::MetadataExt;
    use std::path::Component;

    assert!(
        path.is_absolute()
            && path
                .components()
                .all(|part| matches!(part, Component::RootDir | Component::Normal(_))),
        "private guard requires an absolute trusted directory"
    );
    for directory in path.ancestors() {
        let metadata = fs::symlink_metadata(directory).expect("private directory unavailable");
        assert!(
            metadata.is_dir()
                && !metadata.file_type().is_symlink()
                && (metadata.uid() == uid || metadata.uid() == 0)
                && metadata.mode() & 0o022 == 0,
            "private guard directory chain is not trusted"
        );
    }
}

#[cfg(target_os = "linux")]
fn private_guard_bytes(path: &Path, uid: u32) -> Vec<u8> {
    use std::io::Read;
    use std::os::unix::fs::{MetadataExt, OpenOptionsExt};

    assert!(
        path.is_absolute(),
        "private guard input must be an absolute path"
    );
    private_directory_chain(path.parent().expect("private guard input unavailable"), uid);
    let display = path.to_str().expect("invalid private guard input path");
    assert!(
        !display.contains(['\n', '\r']),
        "invalid private guard input path"
    );
    println!("cargo:rerun-if-changed={display}");
    // O_NOFOLLOW rejects a final symlink; O_NONBLOCK prevents FIFO opens hanging.
    let file = fs::OpenOptions::new()
        .read(true)
        .custom_flags(0x20000 | 0x800)
        .open(path)
        .expect("private guard input unavailable");
    let metadata = file.metadata().expect("private guard input unavailable");
    assert!(
        metadata.is_file()
            && metadata.uid() == uid
            && metadata.nlink() == 1
            && metadata.mode() & 0o077 == 0,
        "private guard input must be an owner-only regular file"
    );
    let mut bytes = Vec::new();
    file.take(4097)
        .read_to_end(&mut bytes)
        .expect("private guard input unavailable");
    bytes
}

#[cfg(target_os = "linux")]
fn private_guard_list(path: &Path, uid: u32) -> Vec<private_guard_build::Entry> {
    private_guard_build::parse(&private_guard_bytes(path, uid))
        .expect("invalid private guard input")
}

#[cfg(target_os = "linux")]
fn configure_private_guard() {
    use std::os::unix::fs::{MetadataExt, OpenOptionsExt};

    println!("cargo:rustc-check-cfg=cfg(fdec_private_guard)");
    println!("cargo:rerun-if-env-changed=FDEC_PRIVATE_GUARD_FILE");
    println!("cargo:rerun-if-changed=src/inference/private_guard_build.rs");
    let Some(path) = env::var_os("FDEC_PRIVATE_GUARD_FILE") else {
        return;
    };
    assert!(
        env::var_os("CARGO_FEATURE_LLAMA_CPP").is_some()
            && env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("linux"),
        "private guard builds require the Linux native CPU backend"
    );
    let uid = private_effective_uid();
    let target = PathBuf::from(
        env::var_os("CARGO_TARGET_DIR").expect("private guard requires a private target directory"),
    );
    private_directory_chain(&target, uid);
    let target_meta = fs::symlink_metadata(&target).expect("private target directory unavailable");
    assert!(
        target_meta.uid() == uid && target_meta.mode() & 0o077 == 0,
        "private guard requires an owner-only target directory"
    );
    let output = PathBuf::from(env::var_os("OUT_DIR").expect("private build output unavailable"));
    private_directory_chain(&output, uid);
    assert!(
        output.starts_with(&target),
        "private build output is outside its target"
    );
    let sentinel = output.join(".fdec-private-guard-always-recheck");
    assert!(
        fs::symlink_metadata(&sentinel)
            .is_err_and(|error| error.kind() == std::io::ErrorKind::NotFound),
        "private guard recheck marker must remain absent"
    );
    // Cargo treats a missing watched file as dirty, so every private build
    // rechecks owner, permissions and contents even when mtimes are preserved.
    println!("cargo:rerun-if-changed={}", sentinel.display());
    let entries = private_guard_list(Path::new(&path), uid);
    let mut source = String::from("const PRIVATE_GUARD_IDENTITIES: &[(&str, bool, bool)] = &[\n");
    for entry in entries {
        source.push_str(&format!(
            "    (\"{}\", {}, {}),\n",
            entry.digest, entry.general, entry.security
        ));
    }
    source.push_str("];\n");
    let mut generated = fs::OpenOptions::new()
        .write(true)
        .create(true)
        .mode(0o600)
        .custom_flags(0x20000 | 0x800)
        .open(output.join("private_guard_identities.rs"))
        .expect("private build output unavailable");
    let metadata = generated
        .metadata()
        .expect("private build output unavailable");
    assert!(
        metadata.is_file()
            && metadata.uid() == uid
            && metadata.nlink() == 1
            && metadata.mode() & 0o077 == 0,
        "private build output must be owner-only"
    );
    generated
        .set_len(0)
        .expect("private build output unavailable");
    generated
        .write_all(source.as_bytes())
        .expect("private build output unavailable");
    println!("cargo:rustc-cfg=fdec_private_guard");
}

#[cfg(not(target_os = "linux"))]
fn configure_private_guard() {
    println!("cargo:rustc-check-cfg=cfg(fdec_private_guard)");
    println!("cargo:rerun-if-env-changed=FDEC_PRIVATE_GUARD_FILE");
    assert!(
        env::var_os("FDEC_PRIVATE_GUARD_FILE").is_none(),
        "private guard builds require a Linux build host"
    );
}

#[cfg(target_os = "linux")]
fn configure_private_shared_guard() {
    use std::os::unix::fs::{MetadataExt, OpenOptionsExt};
    println!("cargo:rustc-check-cfg=cfg(fdec_private_shared_guard)");
    println!("cargo:rerun-if-env-changed=FDEC_PRIVATE_SHARED_GUARD_FILE");
    println!("cargo:rerun-if-changed=src/inference/private_shared_guard_build.rs");
    let Some(path) = env::var_os("FDEC_PRIVATE_SHARED_GUARD_FILE") else {
        return;
    };
    assert!(
        env::var_os("CARGO_FEATURE_LLAMA_CPP_SHARED_LORA").is_some()
            && env::var("CARGO_CFG_TARGET_OS").as_deref() == Ok("linux"),
        "private shared guard requires the Linux shared native backend"
    );
    let uid = private_effective_uid();
    let target = PathBuf::from(
        env::var_os("CARGO_TARGET_DIR").expect("private shared guard requires private target"),
    );
    private_directory_chain(&target, uid);
    let metadata = fs::symlink_metadata(&target).expect("private target unavailable");
    assert!(
        metadata.uid() == uid && metadata.mode() & 0o077 == 0,
        "private target must be owner-only"
    );
    let output = PathBuf::from(env::var_os("OUT_DIR").expect("private output unavailable"));
    private_directory_chain(&output, uid);
    assert!(
        output.starts_with(&target),
        "private output is outside target"
    );
    let sentinel = output.join(".fdec-private-shared-guard-always-recheck");
    assert!(
        fs::symlink_metadata(&sentinel).is_err_and(|e| e.kind() == std::io::ErrorKind::NotFound),
        "private recheck marker must remain absent"
    );
    println!("cargo:rerun-if-changed={}", sentinel.display());
    let entries = private_shared_guard_build::parse(&private_guard_bytes(Path::new(&path), uid))
        .expect("invalid private shared guard input");
    let mut source =
        String::from("const PRIVATE_SHARED_GUARDS: &[(&str, Option<&str>, u8)] = &[\n");
    for entry in entries {
        let adapter = entry
            .adapter
            .map_or_else(|| "None".to_owned(), |d| format!("Some(\"{d}\")"));
        source.push_str(&format!(
            "    (\"{}\", {}, {}),\n",
            entry.base, adapter, entry.role
        ));
    }
    source.push_str("];\n");
    let mut generated = fs::OpenOptions::new()
        .write(true)
        .create(true)
        .mode(0o600)
        .custom_flags(0x20000 | 0x800)
        .open(output.join("private_shared_guard_identities.rs"))
        .expect("private shared guard output unavailable");
    let metadata = generated.metadata().expect("private output unavailable");
    assert!(
        metadata.is_file()
            && metadata.uid() == uid
            && metadata.nlink() == 1
            && metadata.mode() & 0o077 == 0,
        "private output must be owner-only"
    );
    generated.set_len(0).expect("private output unavailable");
    generated
        .write_all(source.as_bytes())
        .expect("private output unavailable");
    println!("cargo:rustc-cfg=fdec_private_shared_guard");
}

#[cfg(not(target_os = "linux"))]
fn configure_private_shared_guard() {
    println!("cargo:rustc-check-cfg=cfg(fdec_private_shared_guard)");
    println!("cargo:rerun-if-env-changed=FDEC_PRIVATE_SHARED_GUARD_FILE");
    assert!(
        env::var_os("FDEC_PRIVATE_SHARED_GUARD_FILE").is_none(),
        "private shared guard requires Linux"
    );
}

fn main() {
    configure_private_guard();
    configure_private_shared_guard();
    println!("cargo:rerun-if-env-changed=FDEC_LLAMA_CPP_DIR");
    println!("cargo:rerun-if-changed=src/inference/native/CMakeLists.txt");
    println!("cargo:rerun-if-changed=src/inference/native/shim.cpp");
    println!("cargo:rerun-if-changed=src/inference/source_integrity.rs");
    if env::var_os("CARGO_FEATURE_LLAMA_CPP").is_none() {
        return;
    }
    let vulkan = env::var_os("CARGO_FEATURE_LLAMA_VULKAN").is_some();
    let avx2 = env::var_os("CARGO_FEATURE_LLAMA_CPP_AVX2").is_some();
    let small_ubatch = env::var_os("CARGO_FEATURE_LLAMA_CPP_SMALL_UBATCH").is_some();
    let q8_kv_cache = env::var_os("CARGO_FEATURE_LLAMA_CPP_Q8_KV_CACHE").is_some();
    let shared_lora = env::var_os("CARGO_FEATURE_LLAMA_CPP_SHARED_LORA").is_some();
    let synthetic_fixtures = env::var_os("CARGO_FEATURE_SYNTHETIC_FIXTURES").is_some();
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
    assert!(
        !shared_lora || os == "linux",
        "FDEC-284: shared LoRA backend is supported only on Linux"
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
        .arg(format!(
            "-DFDEC_SMALL_CPU_UBATCH={}",
            if small_ubatch { "ON" } else { "OFF" }
        ))
        .arg(format!(
            "-DFDEC_CPU_Q8_KV_CACHE={}",
            if q8_kv_cache { "ON" } else { "OFF" }
        ))
        .arg(format!(
            "-DFDEC_SHARED_LORA={}",
            if shared_lora { "ON" } else { "OFF" }
        ))
        .arg(format!(
            "-DFDEC_SHARED_TEST_COUNTERS={}",
            if shared_lora && synthetic_fixtures {
                "ON"
            } else {
                "OFF"
            }
        ))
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
