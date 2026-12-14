FROM rust:1.98.0-bookworm@sha256:4e4a7e7939c17991ab35f2b8c2e67593980f771d28f6b1254b1850f860fd0c7f AS build
WORKDIR /src

COPY Cargo.toml Cargo.lock ./
COPY crates/core/ crates/core/
COPY crates/server/ crates/server/
# Cargo loads the manifests of the other workspace members.
COPY crates/ffi/Cargo.toml crates/ffi/Cargo.toml
COPY crates/ffi/src/lib.rs crates/ffi/src/lib.rs
COPY examples/rust/Cargo.toml examples/rust/Cargo.toml
COPY examples/rust/src/main.rs examples/rust/src/main.rs
COPY docs/sdk/rust/README.md docs/sdk/rust/README.md
COPY training/baseline/prompt.py training/baseline/prompt.py
COPY schemas/classification-v1.schema.json schemas/rest-api-v1.openapi.json schemas/

RUN cargo build --release --locked --package fdemailclassifier-server --bin fdemailclassifier-server

FROM debian:bookworm-20261123-slim@sha256:311f7a192fd9a92b165a86b32fa3aae9005b11849bfb1db2d4fd784559ee464f
LABEL org.opencontainers.image.title="FDEmailClassifier standalone REST service" \
      org.opencontainers.image.source="https://github.com/fedrnv/FDEmailClassifier" \
      org.opencontainers.image.licenses="Apache-2.0"

COPY --from=build /src/target/release/fdemailclassifier-server /usr/local/bin/fdemailclassifier-server
COPY --chmod=0555 deploy/healthcheck.sh /usr/local/bin/fdec-healthcheck
COPY LICENSE NOTICE /usr/share/doc/fdemailclassifier/
COPY docs/legal/THIRD_PARTY.md /usr/share/doc/fdemailclassifier/docs/legal/
COPY docs/api/dependency-audit*.md /usr/share/doc/fdemailclassifier/docs/api/
COPY docs/api/dependency-notices/ /usr/share/doc/fdemailclassifier/docs/api/dependency-notices/

USER 10001:10001
ENTRYPOINT ["/usr/local/bin/fdemailclassifier-server"]
CMD ["--listen", "127.0.0.1:8080"]
