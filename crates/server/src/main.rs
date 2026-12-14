// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0

use std::{net::SocketAddr, process::ExitCode};

use fdemailclassifier_server::serve;

fn main() -> ExitCode {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    match args.as_slice() {
        [arg] if arg == "--help" || arg == "-h" => {
            println!(
                "FDEmailClassifier server\nUsage: fdemailclassifier-server --help | --version | --listen <loopback-address:port>"
            );
            ExitCode::SUCCESS
        }
        [arg] if arg == "--version" || arg == "-V" => {
            println!("fdemailclassifier-server {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        [option, address] if option == "--listen" => {
            let Some(address) = address
                .to_str()
                .and_then(|value| value.parse::<SocketAddr>().ok())
            else {
                eprintln!("A numeric loopback address and port are required.");
                return ExitCode::from(2);
            };
            if !address.ip().is_loopback() || address.port() == 0 {
                eprintln!("A numeric loopback address and nonzero port are required.");
                return ExitCode::from(2);
            }
            let result = tokio::runtime::Builder::new_current_thread()
                .enable_all()
                .build()
                .and_then(|runtime| runtime.block_on(serve(address, None)));
            if result.is_err() {
                eprintln!("Unable to run the loopback service.");
                return ExitCode::FAILURE;
            }
            ExitCode::SUCCESS
        }
        _ => {
            eprintln!("Invalid arguments. Use --help.");
            ExitCode::from(2)
        }
    }
}
