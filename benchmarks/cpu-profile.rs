// SPDX-License-Identifier: Apache-2.0
/// Include this file only from runtime/tests.rs in a disposable Linux checkout.
#[cfg(all(target_os = "linux", feature = "llama-cpp"))]
#[test]
#[ignore = "requires the previously admitted, random-weight technical GGUF"]
fn fdec044_native_cpu_profile() {
    use sha2::{Digest, Sha256};
    use std::fs::File;
    use std::io::{self, Seek};
    use std::time::Instant;

    const ATTEMPTS: u8 = 1;
    const WARMUPS: usize = 5;
    const SAMPLES: usize = 50;
    const TECHNICAL_SHA256: &str =
        "88fe1b7d26a3938d624bcdc3ef652541b1559ce75741a64f53c24ea0a92ec604";

    let path = std::path::PathBuf::from(
        std::env::var_os("FDEC_TEST_GGUF").expect("technical GGUF fixture is required"),
    );
    let mut lease = File::open(&path).expect("cannot open technical GGUF fixture");
    assert_eq!(
        lease.metadata().expect("cannot inspect fixture").len(),
        125_024,
        "technical GGUF fixture size mismatch"
    );
    let mut hash = Sha256::new();
    io::copy(&mut lease, &mut hash).expect("cannot hash technical GGUF fixture");
    assert_eq!(
        format!("{:x}", hash.finalize()),
        TECHNICAL_SHA256,
        "technical GGUF fixture SHA-256 mismatch"
    );
    lease.rewind().expect("cannot rewind fixture");
    let admitted = AdmittedModel {
        path,
        lease: Arc::new(lease),
        evaluated_prompt: None,
    };
    let config = Configuration {
        context_tokens: 2048,
        threads: 2,
        device: Device::Cpu,
        ..Configuration::default()
    };
    let limits = Limits::new(1, Duration::from_secs(120), Duration::from_secs(60)).unwrap();
    let startup = Instant::now();
    let runtime = Runtime::start(admitted, config, limits).expect("native CPU runtime startup");
    let startup_ms = startup.elapsed().as_secs_f64() * 1_000.0;
    assert_eq!(runtime.effective_device(), Device::Cpu);

    let request = || {
        runtime
            .submit(msg(), Settings::new(ATTEMPTS).unwrap())
            .expect("synthetic request submission")
            .wait()
            .expect("synthetic request completion")
    };
    for _ in 0..WARMUPS {
        std::hint::black_box(request());
    }

    let mut latencies_ms = [0.0; SAMPLES];
    let workload = Instant::now();
    for latency in &mut latencies_ms {
        let start = Instant::now();
        std::hint::black_box(request());
        *latency = start.elapsed().as_secs_f64() * 1_000.0;
    }
    let elapsed = workload.elapsed().as_secs_f64();
    latencies_ms.sort_by(f64::total_cmp);
    let status = std::fs::read_to_string("/proc/self/status").expect("cannot read process status");
    let peak_rss_kib: u64 = status
        .lines()
        .find_map(|line| line.strip_prefix("VmHWM:"))
        .and_then(|line| line.trim().strip_suffix(" kB"))
        .and_then(|value| value.trim().parse().ok())
        .expect("Linux process RSS high-water mark");

    let result = serde_json::json!({
        "schema": "fdec-native-cpu-profile/v1",
        "model_sha256": TECHNICAL_SHA256,
        "model_bytes": 125_024,
        "device": "cpu",
        "threads": 2,
        "context_tokens": 2048,
        "classification_attempts": ATTEMPTS,
        "warmups": WARMUPS,
        "completed": SAMPLES,
        "startup_ms": startup_ms,
        "min_ms": latencies_ms[0],
        "p50_ms": (latencies_ms[SAMPLES / 2 - 1] + latencies_ms[SAMPLES / 2]) / 2.0,
        "p95_ms": latencies_ms[(SAMPLES * 95).div_ceil(100) - 1],
        "max_ms": latencies_ms[SAMPLES - 1],
        "elapsed_seconds": elapsed,
        "requests_per_second": SAMPLES as f64 / elapsed,
        "process_peak_rss_kib": peak_rss_kib,
    });
    println!("FDEC_CPU_PROFILE {result}");
}
