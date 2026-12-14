#!/usr/bin/env bash
set -euo pipefail
umask 077
export LC_ALL=C
unset TAR_OPTIONS XZ_DEFAULTS XZ_OPT

fail() { printf '%s\n' "$*" >&2; exit 1; }

readonly archive_cap=536870912
readonly model_size=551378272
readonly model=qwen3-0.6b-stock-q5_k_m.gguf
readonly encoded_model="$model.fdl1"
readonly model_sha=9f4fdff1ed341e750c9ff190d9b0c0f6a4352dd09d47df1c5d6822191226a7db
readonly license_sha=832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e
readonly model_card_blob=a50b19e76f5274f9ec99f5a5d99873dca5bff25e
readonly tar_sha=c5040264a2663f3e0fe0963c4518d54e6292f1a84a7279144ac00ed1079d9df5
readonly xz_sha=9e38d1c49a0817d6c73e49b912a99baf88b8880da472289b43d3e2adfb2b522e
readonly compiler_sha=ad9c7cecc1abde5f9da20189dad25b53bf0ff1c6abd7cfed5545455bbd7b1fc7
readonly liblzma_sha=26b37d25f7ca2a2d348de8ecabacda12e921cd933b21fa069a179760db77219d
readonly -a archive_members=(LICENSE NOTICE PROVENANCE.txt SHA256SUMS UPSTREAM-README.md "$encoded_model")
readonly -a checked_members=(LICENSE NOTICE PROVENANCE.txt UPSTREAM-README.md "$model")

require_digest() {
    local expected=$1 file=$2 digest
    digest=$(sha256sum < "$file")
    [[ "${digest%% *}" == "$expected" ]] || fail "Unexpected SHA-256 for $file"
}

check_model() {
    [[ "$(stat -c '%s' -- "$1")" == "$model_size" ]] || fail "Unexpected stock GGUF size"
    require_digest "$model_sha" "$1"
}

new_private_path() {
    local requested=$1 parent name mode output
    parent=$(realpath -e -- "$(dirname -- "$requested")")
    name=$(basename -- "$requested")
    [[ "$name" != / && "$name" != . && "$name" != .. ]] || fail "Expected a new output name"
    [[ -d "$parent" && -O "$parent" ]] || fail "Output parent must be an owned directory"
    mode=$(stat -c '%a' -- "$parent")
    (( (8#$mode & 077) == 0 )) || fail "Output parent must be private"
    output="$parent/$name"
    [[ ! -e "$output" && ! -L "$output" ]] || fail "Output already exists"
    printf '%s\n' "$output"
}

qualify_tools() {
    tar_bin=$(command -v tar)
    xz_bin=$(command -v xz)
    compiler=$(command -v g++)
    require_digest "$tar_sha" "$tar_bin"
    require_digest "$xz_sha" "$xz_bin"
    require_digest "$compiler_sha" "$compiler"
    require_digest "$liblzma_sha" /usr/lib/x86_64-linux-gnu/liblzma.so.5
}

check_archive_size() {
    local bytes
    bytes=$(stat -c '%s' -- "$1")
    (( bytes > 0 && bytes <= archive_cap )) || fail "Archive exceeds FDUpdate artifact size limit or is empty"
}

publish_archive() {
    local archive=$1 output=$2
    check_archive_size "$archive"
    ln -T -- "$archive" "$output"
}

build_lane_codec() {
    local work=$1
    cat > "$work/lane-codec.cpp" <<'CPP'
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

constexpr std::uint64_t model_size = 551378272;
constexpr std::size_t blocks_per_group = 16384;
constexpr std::size_t header_limit = 16 * 1024 * 1024;
constexpr std::uint32_t gguf_magic = 0x46554747;
constexpr std::uint32_t encoded_magic = 0x314c4446;

class Header {
public:
    explicit Header(std::fstream& file) : bytes_(header_limit) {
        file.seekg(0);
        file.read(reinterpret_cast<char*>(bytes_.data()), bytes_.size());
    }

    std::uint64_t take(std::size_t length) {
        const auto start = position_;
        skip(length);
        std::uint64_t value = 0;
        for (std::size_t byte = 0; byte < length; ++byte) {
            value |= static_cast<std::uint64_t>(bytes_[start + byte]) << (8 * byte);
        }
        return value;
    }

    void skip(std::uint64_t length) {
        if (length > bytes_.size() - position_) {
            throw std::runtime_error("GGUF metadata exceeds its fixed header bound");
        }
        position_ += length;
    }

    void skip_value(std::uint64_t kind, std::uint64_t count = 1) {
        static constexpr std::array<unsigned, 13> sizes{1, 1, 2, 2, 4, 4, 4, 1, 0, 0, 8, 8, 8};
        if (kind >= sizes.size() || kind == 9 || count > header_limit) {
            throw std::runtime_error("Unsupported GGUF metadata kind or count");
        }
        if (kind == 8) {
            for (std::uint64_t index = 0; index < count; ++index) {
                skip(take(8));
            }
        } else {
            skip(sizes[kind] * count);
        }
    }

    std::uint64_t aligned_position() const {
        return (position_ + 31) / 32 * 32;
    }

private:
    std::vector<unsigned char> bytes_;
    std::size_t position_ = 0;
};

struct Tensor {
    std::uint64_t offset;
    std::uint64_t blocks;
    std::size_t width;
    bool encoded;
};

std::vector<Tensor> read_layout(Header& header, bool encode) {
    if (header.take(4) != (encode ? gguf_magic : encoded_magic) || header.take(4) != 3 ||
        header.take(8) != 311) {
        throw std::runtime_error("Unexpected stock GGUF or lane header");
    }
    const auto metadata = header.take(8);
    if (metadata > 128) {
        throw std::runtime_error("Unexpected stock metadata count");
    }
    for (std::uint64_t index = 0; index < metadata; ++index) {
        header.skip(header.take(8));
        const auto kind = header.take(4);
        if (kind == 9) {
            const auto inner_kind = header.take(4);
            header.skip_value(inner_kind, header.take(8));
        } else {
            header.skip_value(kind);
        }
    }

    std::vector<Tensor> tensors;
    for (int index = 0; index < 311; ++index) {
        header.skip(header.take(8));
        const auto dimension_count = header.take(4);
        if (dimension_count == 0 || dimension_count > 4) {
            throw std::runtime_error("Unexpected tensor rank");
        }
        std::uint64_t elements = 1;
        for (std::uint64_t dimension = 0; dimension < dimension_count; ++dimension) {
            const auto length = header.take(8);
            if (length == 0 || length > model_size / elements) {
                throw std::runtime_error("Unexpected tensor dimensions");
            }
            elements *= length;
        }
        const auto kind = header.take(4);
        const auto offset = header.take(8);
        if (kind == 0) {
            tensors.push_back({offset, elements, 4, false});
        } else if ((kind == 13 || kind == 14) && elements % 256 == 0) {
            tensors.push_back({offset, elements / 256, kind == 13 ? 176U : 210U, true});
        } else {
            throw std::runtime_error("Unexpected tensor kind or block size");
        }
    }

    const auto data_offset = header.aligned_position();
    std::sort(tensors.begin(), tensors.end(), [](const Tensor& left, const Tensor& right) {
        return left.offset < right.offset;
    });
    std::uint64_t end = data_offset;
    for (auto& tensor : tensors) {
        if (tensor.offset > model_size - data_offset) {
            throw std::runtime_error("Tensor offset exceeds GGUF");
        }
        tensor.offset += data_offset;
        if (tensor.offset < end || tensor.blocks > (model_size - tensor.offset) / tensor.width) {
            throw std::runtime_error("Invalid or overlapping tensor extent");
        }
        end = tensor.offset + tensor.blocks * tensor.width;
    }
    return tensors;
}

void transpose(std::fstream& file, const Tensor& tensor, bool encode,
               std::vector<char>& input, std::vector<char>& output) {
    for (std::uint64_t start = 0; start < tensor.blocks; start += blocks_per_group) {
        const auto rows = std::min<std::uint64_t>(blocks_per_group, tensor.blocks - start);
        const auto group_offset = tensor.offset + start * tensor.width;
        const auto group_length = rows * tensor.width;
        file.seekg(group_offset);
        file.read(input.data(), group_length);
        for (std::size_t lane = 0; lane < tensor.width; ++lane) {
            for (std::size_t row = 0; row < rows; ++row) {
                const auto block_index = row * tensor.width + lane;
                const auto lane_index = lane * rows + row;
                if (encode) {
                    output[lane_index] = input[block_index];
                } else {
                    output[block_index] = input[lane_index];
                }
            }
        }
        file.seekp(group_offset);
        file.write(output.data(), group_length);
    }
}

int main(int argc, char** argv) {
    try {
        if (argc != 3 || (std::string(argv[1]) != "encode" && std::string(argv[1]) != "decode")) {
            throw std::runtime_error("Expected encode or decode and one owned model file");
        }
        const bool encode = std::string(argv[1]) == "encode";
        std::fstream file;
        file.exceptions(std::ios::failbit | std::ios::badbit);
        file.open(argv[2], std::ios::in | std::ios::out | std::ios::binary);
        file.seekg(0, std::ios::end);
        if (file.tellg() != model_size) {
            throw std::runtime_error("Unexpected model file size");
        }
        Header header(file);
        const auto tensors = read_layout(header, encode);
        std::vector<char> input(blocks_per_group * 210);
        std::vector<char> output(blocks_per_group * 210);
        for (const auto& tensor : tensors) {
            if (tensor.encoded) {
                transpose(file, tensor, encode, input, output);
            }
        }
        file.seekp(0);
        file.write(encode ? "FDL1" : "GGUF", 4);
        file.close();
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "Stock tensor lane transform: " << error.what() << '\n';
        return 1;
    }
}
CPP
    "$compiler" -std=c++17 -O3 -Wall -Wextra -Werror "$work/lane-codec.cpp" -o "$work/lane-codec"
}

unpack_archive() (
    local archive=$1 expected_sha=$2 output=$3 work payload member limit
    [[ -f "$archive" && ! -L "$archive" ]] || fail "Expected a regular stock archive"
    [[ "$expected_sha" =~ ^[0-9a-f]{64}$ ]] || fail "Expected the published archive SHA-256"
    output=$(new_private_path "$output")
    check_archive_size "$archive"
    qualify_tools

    work=$(mktemp -d -- "$(dirname -- "$output")/.stock-unpack.XXXXXXXX")
    trap 'rm -rf -- "$work"' EXIT
    payload="$work/payload"
    mkdir -- "$payload"
    head -c "$((archive_cap + 1))" -- "$archive" > "$work/input.tar.xz"
    check_archive_size "$work/input.tar.xz"
    require_digest "$expected_sha" "$work/input.tar.xz"

    # Limit expanded data to the fixed model and 1 MiB of tar metadata.
    "$xz_bin" -T1 --memlimit-decompress=64MiB -dc -- "$work/input.tar.xz" \
        | head -c "$((model_size + 1048577))" > "$work/package.tar"
    (( $(stat -c '%s' -- "$work/package.tar") <= model_size + 1048576 )) \
        || fail "Uncompressed stock archive exceeds its bound"
    printf '%s\n' "${archive_members[@]}" > "$work/expected-members"
    "$tar_bin" --force-local --absolute-names -tf "$work/package.tar" \
        | cmp -s -- "$work/expected-members" - || fail "Unexpected archive member names or order"
    "$tar_bin" --force-local --absolute-names --numeric-owner -tvf "$work/package.tar" \
        | awk 'substr($0, 1, 1) != "-" { bad = 1 } END { exit bad || NR != 6 }' \
        || fail "Archive members must be six regular files"
    for member in "${archive_members[@]}"; do
        limit=1048576
        if [[ "$member" == "$encoded_model" ]]; then
            limit=$model_size
        fi
        "$tar_bin" --force-local --absolute-names --occurrence=1 -xOf "$work/package.tar" -- "$member" \
            | head -c "$((limit + 1))" > "$payload/$member"
        (( $(stat -c '%s' -- "$payload/$member") <= limit )) || fail "Archive member exceeds its bound: $member"
    done

    build_lane_codec "$work"
    mv -T -- "$payload/$encoded_model" "$payload/$model"
    "$work/lane-codec" decode "$payload/$model"
    check_model "$payload/$model"
    require_digest "$license_sha" "$payload/LICENSE"
    [[ "$(git -C "$work" hash-object --no-filters -- "$payload/UPSTREAM-README.md")" == "$model_card_blob" ]] \
        || fail "Unexpected model card digest"
    (
        cd -- "$payload"
        sha256sum -- "${checked_members[@]}" | cmp -- SHA256SUMS -
    ) || fail "Decoded stock file checksums do not match"
    mv --no-copy --no-clobber --no-target-directory -- "$payload" "$output"
    [[ ! -e "$payload" ]] || fail "Output already exists"
)

[[ "${BASH_SOURCE[0]}" == "$0" ]] || return 0
[[ "$(uname -sm)" == "Linux x86_64" ]] || fail "Linux x86_64 is required"
if [[ "${1-}" == --unpack ]]; then
    [[ $# == 4 ]] || fail "Usage: stock-model.sh --unpack ARCHIVE.tar.xz ARCHIVE_SHA256 DESTINATION"
    unpack_archive "$2" "$3" "$4"
    exit
fi
[[ $# == 7 ]] || fail "Usage: stock-model.sh STOCK_DIR MODEL_CARD LLAMA_CHECKOUT WINDOWS_PYTHON WINDOWS_SCRATCH NATIVE_BUILD OUTPUT.tar.xz"
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd -P)
stock=$(realpath -s -- "$1")
card=$(realpath -s -- "$2")
llama=$(realpath -e -- "$3")
python=$(realpath -e -- "$4")
windows_scratch=$(realpath -e -- "$5")
native=$(realpath -e -- "$6")
output=$(new_private_path "$7")
[[ "$output" == *.tar.xz ]] || fail "Output must be a new .tar.xz file"
qualify_tools
profile="$repo/training/baseline/qwen-stock-v1.json"
lock="$repo/models/export-model-requirements-win-py314.txt"
[[ "$(git -C "$llama" hash-object --no-filters -- "$profile")" == 11dc7c73fd223c384787eab1f4ef795cced0aae3 ]] || fail "Unexpected stock profile"
[[ "$(sed 's/\r$//' "$lock" | git -C "$llama" hash-object --stdin)" == a0ffc5534ec90cbb79b65f52a908a77d955b5c1f ]] || fail "Unexpected converter wheel lock"

revision=29b52d398b294509746ec0a3f28948a3107c0213
[[ "$(git -C "$llama" rev-parse HEAD)" == "$revision" ]] || fail "Unexpected llama.cpp revision"
[[ -z "$(git -C "$llama" status --porcelain --untracked-files=all)" ]] || fail "llama.cpp checkout is dirty"
(
    cd -- "$llama"
    sha256sum --strict -c <<'CHECKSUMS'
94f29bbed6a22c35b992c5c6ebf0e7c92f13b836b90f36f461c9cf2f0f1d010d  LICENSE
297502d115010e97b996e20dc9cdcfc90ee293df9b616259e5a646b64f410630  convert_hf_to_gguf.py
CHECKSUMS
)
[[ -f "$card" && ! -L "$card" ]] || fail "Missing exact upstream model card"
[[ "$(git -C "$llama" hash-object --no-filters -- "$card")" == "$model_card_blob" ]] || fail "Unexpected model card digest"

# Verify at NTFS speed using the existing stock baseline verifier.
"$python" -I -B -c '
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]) / "training" / "baseline"))
from local_model import verify_snapshot

verify_snapshot(sys.argv[2])
' "$(wslpath -w "$repo")" "$(wslpath -w "$stock")"

quantizer="$native/bin/llama-quantize"
[[ -x "$quantizer" ]] || fail "Missing native CPU quantizer"
require_digest 74c8333d5e995b20a7d927e6127f25ff0a8fd9d5ae8994dbd3424a0927c81c12 "$quantizer"
require_digest 90171ac461b61ca6861d42af5355069ed4656975fd1e67a63235d2d458f66a29 "$native/CMakeCache.txt"
grep -Fqx "CMAKE_HOME_DIRECTORY:INTERNAL=$llama" "$native/CMakeCache.txt" || fail "Build source mismatch"
grep -Fqx 'GGML_CPU:BOOL=ON' "$native/CMakeCache.txt" || fail "Expected GGML_CPU=ON"
for option in GGML_NATIVE GGML_CUDA GGML_HIP GGML_VULKAN GGML_METAL GGML_SYCL GGML_OPENCL GGML_MUSA GGML_RPC GGML_WEBGPU; do
    grep -Fqx "$option:BOOL=OFF" "$native/CMakeCache.txt" || fail "Expected $option=OFF"
done

work=$(mktemp -d -- "$(dirname -- "$output")/.stock-model.XXXXXXXX")
converter_work=
trap 'rm -rf -- "$work"; if [[ -n "$converter_work" ]]; then rm -rf -- "$converter_work"; fi' EXIT
converter_work=$(mktemp -d -- "$windows_scratch/.stock-conversion.XXXXXXXX")
payload="$work/payload"
mkdir -- "$payload"
mkdir -- "$converter_work/source"
git -C "$llama" archive "$revision" -- convert_hf_to_gguf.py conversion gguf-py \
    | "$tar_bin" -xf - -C "$converter_work/source"
converter="$converter_work/source/convert_hf_to_gguf.py"
cat > "$converter_work/metadata.json" <<'JSON'
{
  "general.author": "Qwen",
  "general.description": "Stock Qwen3-0.6B safetensors converted to F16 GGUF and quantized to Q5_K_M.",
  "general.license.name": "Apache-2.0",
  "general.license.link": "https://huggingface.co/Qwen/Qwen3-0.6B/blob/c1899de289a04d12100db370d81485cdf75e47ca/LICENSE",
  "general.source.url": "https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca"
}
JSON

# WSL passes Windows paths to the audited Windows Python wheel environment.
# Explicitly set the offline switches inside that process.
"$python" -I -B -c '
from importlib.metadata import version
import os
import runpy
import sys
from pathlib import Path

if sys.platform != "win32" or sys.version_info[:3] != (3, 14, 5):
    raise SystemExit("Expected the audited Windows Python 3.14.5 environment")
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    requirement = line.split()[0]
    package, expected = requirement.split("==", 1)
    if version(package) != expected:
        raise SystemExit(f"Unexpected converter dependency version: {package}")
os.environ.update(
    HF_HUB_OFFLINE="1",
    HF_HUB_DISABLE_IMPLICIT_TOKEN="1",
    HF_HUB_DISABLE_TELEMETRY="1",
    TRANSFORMERS_OFFLINE="1",
    OMP_NUM_THREADS="1",
)
os.environ.pop("NO_LOCAL_GGUF", None)
import torch
if torch.version.cuda is not None or torch.version.hip is not None:
    raise SystemExit("Expected the audited CPU-only PyTorch wheel")
sys.argv = sys.argv[2:]
sys.path.insert(0, str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0], run_name="__main__")
' "$(wslpath -w "$lock")" "$(wslpath -w "$converter")" "$(wslpath -w "$stock")" \
    --outfile "$(wslpath -w "$converter_work/base-f16.gguf")" --outtype f16 --model-name Qwen3-0.6B \
    --metadata "$(wslpath -w "$converter_work/metadata.json")"
"$python" -I -B -c '
import msvcrt
import os
import shutil
import sys

msvcrt.setmode(sys.stdout.fileno(), os.O_BINARY)
with open(sys.argv[1], "rb") as source:
    shutil.copyfileobj(source, sys.stdout.buffer, 4 * 1024 * 1024)
' "$(wslpath -w "$converter_work/base-f16.gguf")" > "$work/base-f16.gguf"
[[ "$(stat -c '%s' "$work/base-f16.gguf")" == "$(stat -c '%s' "$converter_work/base-f16.gguf")" ]] \
    || fail "Transferred F16 byte count mismatch"
"$quantizer" "$work/base-f16.gguf" "$payload/$model" Q5_K_M 1
check_model "$payload/$model"
[[ "$(git -C "$llama" rev-parse HEAD)" == "$revision" && -z "$(git -C "$llama" status --porcelain --untracked-files=all)" ]] \
    || fail "llama.cpp source changed during assembly"

cp -- "$stock/LICENSE" "$payload/LICENSE"
cp -- "$card" "$payload/UPSTREAM-README.md"
cat > "$payload/NOTICE" <<'NOTICE'
Qwen3-0.6B by Qwen. The upstream model is licensed under Apache-2.0.
The upstream LICENSE identifies Copyright 2024 Alibaba Cloud.
Upstream source: https://huggingface.co/Qwen/Qwen3-0.6B/tree/c1899de289a04d12100db370d81485cdf75e47ca
Modification: converted the stock safetensors to F16 GGUF and quantized to Q5_K_M for CPU use.
The package contains no fine-tuning, adapters, training data or llama.cpp binaries.
See LICENSE, UPSTREAM-README.md and PROVENANCE.txt for upstream attribution and source identities.
NOTICE
{
    printf 'model=Qwen/Qwen3-0.6B\nmodel_revision=c1899de289a04d12100db370d81485cdf75e47ca\n'
    printf 'license=Apache-2.0\nconversion=f16\nquantization=Q5_K_M\nquantization_threads=1\n'
    printf 'safetensors_sha256=f47f71177f32bcd101b7573ec9171e6a57f4f4d31148d38e382306f42996874b\n'
    printf 'upstream_model_card_git_blob=a50b19e76f5274f9ec99f5a5d99873dca5bff25e\n'
    printf 'llama_cpp_revision=%s\n' "$revision"
    printf 'stock_profile_sha256=%s\n' "$(sha256sum "$profile" | cut -d' ' -f1)"
    printf 'converter_sha256=%s\n' "$(sha256sum "$converter" | cut -d' ' -f1)"
    printf 'quantizer_sha256=%s\n' "$(sha256sum "$quantizer" | cut -d' ' -f1)"
    printf 'python_wheel_lock_sha256=%s\n' "$(sed 's/\r$//' "$lock" | sha256sum | cut -d' ' -f1)"
    printf 'transport=tar.xz\ntransport_layout=FDL1\ntensor_lane_group_blocks=16384\n'
    printf 'xz_threads=4\nxz_preset=5\nxz_block_size=24MiB\nxz_check=crc64\n'
    printf 'tar_executable_sha256=%s\nxz_executable_sha256=%s\nliblzma_sha256=%s\nlane_compiler_sha256=%s\n' \
        "$tar_sha" "$xz_sha" "$liblzma_sha" "$compiler_sha"
    printf 'public_redistribution_approved=false\nproduction_admission=false\n'
} > "$payload/PROVENANCE.txt"
(
    cd -- "$payload"
    sha256sum -- "${checked_members[@]}" > SHA256SUMS
)
build_lane_codec "$work"
mv -T -- "$payload/$model" "$payload/$encoded_model"
"$work/lane-codec" encode "$payload/$encoded_model"
(
    cd -- "$payload"
    "$tar_bin" --force-local --format=gnu --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
        --mode='u=rw,go=r' -cf "$work/package.tar" -- "${archive_members[@]}"
)
"$xz_bin" -T4 -5 --block-size=24MiB --memlimit-compress=1GiB --no-adjust --check=crc64 --stdout \
    -- "$work/package.tar" > "$work/package.tar.xz"
publish_archive "$work/package.tar.xz" "$output"
sha256sum -- "$output"
