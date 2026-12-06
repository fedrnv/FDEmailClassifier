// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
#include "llama.h"

#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <limits>
#include <memory>
#include <mutex>
#include <new>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <fcntl.h>
#include <io.h>
#endif

namespace {
constexpr int ok = 0;
constexpr int invalid_input = 1;
constexpr int invalid_model = 2;
constexpr int context_limit = 3;
constexpr int output_limit = 4;
constexpr int failure = 5;
constexpr int cancelled = 6;

struct ModelDeleter { void operator()(llama_model *p) const { if (p) llama_model_free(p); } };
struct ContextDeleter { void operator()(llama_context *p) const { if (p) llama_free(p); } };
struct SamplerDeleter { void operator()(llama_sampler *p) const { if (p) llama_sampler_free(p); } };
struct FileDeleter { void operator()(std::FILE *p) const { if (p) std::fclose(p); } };
struct Model {
    // Destroy the context and model before closing their borrowed input stream.
    std::unique_ptr<std::FILE, FileDeleter> stream;
    std::unique_ptr<llama_model, ModelDeleter> model;
    std::unique_ptr<llama_context, ContextDeleter> context;
    uint32_t context_tokens;
    bool cpu;
};
struct AbortGuard {
    llama_context *context;
    ~AbortGuard() {
        // Backends can execute asynchronously; the callback's borrowed Rust
        // state must outlive all work submitted to this context.
        llama_synchronize(context);
        llama_set_abort_callback(context, nullptr, nullptr);
    }
};
struct EmbeddingGuard {
    llama_context *context;
    ~EmbeddingGuard() {
        llama_synchronize(context);
        llama_set_embeddings(context, false);
    }
};
std::once_flag initialized;
void discard_log(ggml_log_level, const char *, void *) {}
void initialize() { std::call_once(initialized, [] { llama_log_set(discard_log, nullptr); llama_backend_init(); }); }

int finish_open(std::unique_ptr<Model> model, uint32_t context_tokens, uint32_t threads, int gpu, void **out) {
    if (!model->model || llama_model_has_encoder(model->model.get()) || !llama_model_has_decoder(model->model.get())) return invalid_model;
    auto cp = llama_context_default_params();
    cp.offload_kqv = gpu != 0;
    cp.n_ctx = context_tokens;
    cp.n_batch = context_tokens;
    cp.n_ubatch = context_tokens;
#ifdef FDEC_SMALL_CPU_UBATCH
    // The logical batch and context remain unchanged. Non-causal attention
    // requires an unsplit batch in the pinned backend, so it is restored below.
    if (!gpu) cp.n_ubatch = std::min(context_tokens, uint32_t{512});
#endif
    cp.n_threads = static_cast<int32_t>(threads);
    cp.n_threads_batch = static_cast<int32_t>(threads);
    model->context.reset(llama_init_from_model(model->model.get(), cp));
#ifdef FDEC_SMALL_CPU_UBATCH
    if (model->context && !gpu && cp.n_ubatch < context_tokens && !llama_get_causal_attn(model->context.get())) {
        model->context.reset();
        cp.n_ubatch = context_tokens;
        model->context.reset(llama_init_from_model(model->model.get(), cp));
    }
#endif
    if (!model->context || llama_n_ctx(model->context.get()) < context_tokens || llama_n_batch(model->context.get()) < context_tokens) return invalid_model;
#ifdef FDEC_SMALL_CPU_UBATCH
    if (llama_n_ubatch(model->context.get()) < cp.n_ubatch) return invalid_model;
#endif
    model->context_tokens = context_tokens;
    model->cpu = gpu == 0;
    *out = model.release();
    return ok;
}
}

extern "C" int fdec_gpu_available() noexcept {
    try { initialize(); return llama_supports_gpu_offload() ? 1 : 0; } catch (...) { return 0; }
}

extern "C" int fdec_model_open(const char *path, uint32_t context_tokens, uint32_t threads, int gpu, void **out) noexcept {
    if (!path || !out || (gpu != 0 && gpu != 1) || context_tokens < 8 || context_tokens > 8192 || threads == 0 || threads > 16) return invalid_input;
    *out = nullptr;
    try {
        initialize();
        if (gpu && !llama_supports_gpu_offload()) return failure;
        auto model = std::unique_ptr<Model>(new (std::nothrow) Model{});
        if (!model) return failure;
        auto mp = llama_model_default_params();
        mp.n_gpu_layers = gpu ? -1 : 0;
        model->model.reset(llama_model_load_from_file(path, mp));
        return finish_open(std::move(model), context_tokens, threads, gpu, out);
    } catch (...) { return failure; }
}

#ifdef _WIN32
extern "C" int fdec_model_open_windows_handle(void *source, uint32_t context_tokens, uint32_t threads, int gpu, void **out) noexcept {
    if (!source || !out || (gpu != 0 && gpu != 1) || context_tokens < 8 || context_tokens > 8192 || threads == 0 || threads > 16) return invalid_input;
    *out = nullptr;
    try {
        initialize();
        if (gpu && !llama_supports_gpu_offload()) return failure;
        HANDLE duplicate = nullptr;
        if (!DuplicateHandle(GetCurrentProcess(), static_cast<HANDLE>(source), GetCurrentProcess(), &duplicate,
                             0, FALSE, DUPLICATE_SAME_ACCESS)) return failure;
        const int fd = _open_osfhandle(reinterpret_cast<intptr_t>(duplicate), _O_RDONLY | _O_BINARY);
        if (fd < 0) { CloseHandle(duplicate); return failure; }
        std::FILE *raw = _fdopen(fd, "rb");
        if (!raw) { _close(fd); return failure; }
        std::unique_ptr<std::FILE, FileDeleter> stream(raw);
        if (_fseeki64(stream.get(), 0, SEEK_SET) != 0) return failure;
        auto model = std::unique_ptr<Model>(new (std::nothrow) Model{});
        if (!model) return failure;
        model->stream = std::move(stream);
        auto mp = llama_model_default_params();
        mp.n_gpu_layers = gpu ? -1 : 0;
        model->model.reset(llama_model_load_from_file_ptr(model->stream.get(), mp));
        return finish_open(std::move(model), context_tokens, threads, gpu, out);
    } catch (...) { return failure; }
}
#endif

extern "C" void fdec_model_close(void *handle) noexcept {
    try { delete static_cast<Model *>(handle); } catch (...) {}
}

extern "C" int fdec_model_tokenize(void *handle, const uint8_t *input, size_t input_len,
                                  int32_t *tokens, size_t capacity, size_t *written) noexcept {
    if (!handle || !input || !tokens || !written || input_len == 0 || input_len > 16384 || capacity == 0 || capacity > 8192) return invalid_input;
    *written = 0;
    try {
        auto *model = static_cast<Model *>(handle);
        const auto *vocab = llama_model_get_vocab(model->model.get());
        if (!vocab) return invalid_model;
        int32_t n = llama_tokenize(vocab, reinterpret_cast<const char *>(input), static_cast<int32_t>(input_len),
                                   tokens, static_cast<int32_t>(capacity), true, true);
        if (n < 0) return context_limit;
        if (n == 0 || static_cast<size_t>(n) > capacity) return invalid_input;
        *written = static_cast<size_t>(n);
        return ok;
    } catch (...) { return failure; }
}

// Validate the exact serialized untrusted region using the loaded, separately
// hash-qualified Qwen vocabulary. This does not grant model-use authority.
extern "C" int fdec_model_validate_untrusted_span(void *handle, const uint8_t *input, size_t input_len,
                                                   size_t start, size_t end, int general,
                                                   ggml_abort_callback abort, void *abort_data) noexcept {
    if (!handle || !input || input_len == 0 || input_len > 16384 || start >= end || end > input_len ||
        (general != 0 && general != 1)) return invalid_input;
    try {
        auto *model = static_cast<Model *>(handle);
        const auto *vocab = llama_model_get_vocab(model->model.get());
        if (!vocab || llama_vocab_type(vocab) != LLAMA_VOCAB_TYPE_BPE || llama_vocab_n_tokens(vocab) != 151936 ||
            llama_vocab_get_add_bos(vocab) || llama_vocab_get_add_eos(vocab) || llama_vocab_get_add_sep(vocab)) return invalid_model;
        char pre[32] = {};
        const int32_t pre_len = llama_model_meta_val_str(model->model.get(), "tokenizer.ggml.pre", pre, sizeof(pre));
        if (pre_len != 5 || std::string_view(pre, 5) != "qwen2") return invalid_model;
        const auto stopped = [&]() { return abort && abort(abort_data); };
        if (stopped()) return cancelled;
        const std::string_view text(reinterpret_cast<const char *>(input), input_len);
        if (text[start] != '{' || text[end - 1] != '}') return invalid_input;
        if (general) {
            constexpr std::string_view head = "<|im_start|>system\n";
            constexpr std::string_view before_user = "<|im_end|>\n<|im_start|>user\n";
            constexpr std::string_view tail = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
            if (start < head.size() + before_user.size() || text.substr(0, head.size()) != head ||
                text.substr(start - before_user.size(), before_user.size()) != before_user ||
                text.substr(end) != tail) return invalid_input;
            const auto system = text.substr(head.size(), start - head.size() - before_user.size());
            if (system.empty() || system.find_first_of("<>") != std::string_view::npos) return invalid_input;
        } else if (start != 0 || end != input_len) return invalid_input;

        const int32_t count = llama_vocab_n_tokens(vocab);
        std::vector<uint8_t> special(static_cast<size_t>(count), 0);
        for (int32_t id = 0; id < count; ++id) {
            const auto attr = llama_vocab_get_attr(vocab, id);
            if ((attr & (LLAMA_TOKEN_ATTR_CONTROL | LLAMA_TOKEN_ATTR_USER_DEFINED | LLAMA_TOKEN_ATTR_UNKNOWN)) ||
                llama_vocab_is_eog(vocab, id)) special[static_cast<size_t>(id)] = 1;
        }
        for (const llama_token id : {llama_vocab_bos(vocab), llama_vocab_eos(vocab), llama_vocab_eot(vocab),
             llama_vocab_sep(vocab), llama_vocab_pad(vocab), llama_vocab_mask(vocab), llama_vocab_fim_pre(vocab),
             llama_vocab_fim_suf(vocab), llama_vocab_fim_mid(vocab), llama_vocab_fim_pad(vocab),
             llama_vocab_fim_rep(vocab), llama_vocab_fim_sep(vocab)}) {
            if (id >= count) return invalid_model;
            if (id >= 0) special[static_cast<size_t>(id)] = 1;
        }
        // Exact vocabulary was reviewed in all three selected immutable GGUFs.
        // Include the backend's autodetected </s> in addition to GGUF types.
        constexpr std::string_view expected_markers[] = {
            "<|endoftext|>", "<|im_start|>", "<|im_end|>", "<|object_ref_start|>",
            "<|object_ref_end|>", "<|box_start|>", "<|box_end|>", "<|quad_start|>",
            "<|quad_end|>", "<|vision_start|>", "<|vision_end|>", "<|vision_pad|>",
            "<|image_pad|>", "<|video_pad|>", "<tool_call>", "</tool_call>",
            "<|fim_prefix|>", "<|fim_middle|>", "<|fim_suffix|>", "<|fim_pad|>",
            "<|repo_name|>", "<|file_sep|>", "<tool_response>", "</tool_response>",
            "<think>", "</think>", "</s>"
        };
        constexpr llama_token expected_ids[] = {
            151643, 151644, 151645, 151646, 151647, 151648, 151649, 151650, 151651,
            151652, 151653, 151654, 151655, 151656, 151657, 151658, 151659, 151660,
            151661, 151662, 151663, 151664, 151665, 151666, 151667, 151668, 128247
        };
        static_assert(sizeof(expected_markers) / sizeof(expected_markers[0]) == sizeof(expected_ids) / sizeof(expected_ids[0]));
        bool seen[sizeof(expected_markers) / sizeof(expected_markers[0])] = {};
        size_t special_count = 0, special_bytes = 0;
        for (int32_t id = 0; id < count; ++id) {
            if (!special[static_cast<size_t>(id)]) continue;
            if (stopped()) return cancelled;
            const char *raw = llama_vocab_get_text(vocab, id);
            if (!raw) return invalid_model;
            size_t len = 0;
            while (len <= 512 && raw[len] != '\0') ++len;
            if (len == 0 || len > 512 || raw[0] != '<' || ++special_count > 4096 ||
                (special_bytes += len) > 262144) return invalid_model;
            const std::string_view marker(raw, len);
            bool found = false;
            for (size_t i = 0; i < sizeof(expected_markers) / sizeof(expected_markers[0]); ++i) {
                if (marker == expected_markers[i] && id == expected_ids[i]) {
                    if (seen[i]) return invalid_model;
                    seen[i] = true;
                    found = true;
                    break;
                }
            }
            if (!found) return invalid_model;
            for (size_t pos = text.find(marker); pos != std::string_view::npos; pos = text.find(marker, pos + 1)) {
                if (pos < end && pos + len > start) return invalid_input;
            }
        }
        if (special_count != sizeof(expected_markers) / sizeof(expected_markers[0])) return invalid_model;
        auto special_ids = [&](std::string_view value, bool add_special, std::vector<llama_token> &out) -> int {
            std::vector<llama_token> tokens(model->context_tokens);
            const int32_t n = llama_tokenize(vocab, value.data(), static_cast<int32_t>(value.size()),
                                             tokens.data(), static_cast<int32_t>(tokens.size()), add_special, true);
            if (n < 0) return context_limit;
            if (n == 0 || static_cast<size_t>(n) > tokens.size()) return invalid_input;
            for (int32_t index = 0; index < n; ++index) {
                const llama_token id = tokens[static_cast<size_t>(index)];
                if (id < 0 || id >= count) return invalid_model;
                if (special[static_cast<size_t>(id)]) out.push_back(id);
            }
            return ok;
        };
        std::vector<llama_token> observed, expected;
        int result = special_ids(text, general != 0, observed);
        if (result != ok) return result;
        if (general) {
            std::string baseline(text.substr(0, start));
            baseline += "{}";
            baseline.append(text.substr(end));
            result = special_ids(baseline, true, expected);
            if (result != ok) return result;
        }
        if (stopped()) return cancelled;
        return observed == expected ? ok : invalid_input;
    } catch (...) { return failure; }
}

extern "C" int fdec_model_security_features(void *handle, const uint8_t *input, size_t input_len,
                                            float *output, size_t capacity, size_t *written,
                                            ggml_abort_callback abort, void *abort_data) noexcept {
    if (!handle || !input || !output || !written || input_len == 0 || input_len > 16384 || capacity == 0 || capacity > 4096) return invalid_input;
    *written = 0;
    try {
        auto *model = static_cast<Model *>(handle);
        if (!model->cpu) return failure;
        const auto *vocab = llama_model_get_vocab(model->model.get());
        const int32_t dimensions = llama_model_n_embd_out(model->model.get());
        if (!vocab || dimensions <= 0 || dimensions > 4096 || static_cast<size_t>(dimensions) > capacity ||
            llama_vocab_n_tokens(vocab) <= 0 || llama_vocab_n_tokens(vocab) > 200000) return invalid_model;
        const size_t budget = std::min<size_t>(model->context_tokens, 2048);
        std::vector<llama_token> tokens(budget);
        const int32_t n = llama_tokenize(vocab, reinterpret_cast<const char *>(input), static_cast<int32_t>(input_len),
                                         tokens.data(), static_cast<int32_t>(tokens.size()), false, true);
        if (n < 0) return context_limit;
        if (n == 0 || static_cast<size_t>(n) > budget) return invalid_input;
        auto *context = model->context.get();
        if (llama_pooling_type(context) != LLAMA_POOLING_TYPE_NONE) return invalid_model;
        llama_set_abort_callback(context, abort, abort_data);
        AbortGuard abort_guard{context};
        llama_set_embeddings(context, true);
        EmbeddingGuard embedding_guard{context};
        const auto stopped = [&]() { return abort && abort(abort_data); };
        if (stopped()) return cancelled;
        auto *memory = llama_get_memory(context);
        if (!memory) return invalid_model;
        llama_memory_clear(memory, true);
        const int32_t first = n > 128 ? n - 128 : 0;
        std::vector<int8_t> selected(static_cast<size_t>(n), 0);
        for (int32_t i = first; i < n; ++i) selected[static_cast<size_t>(i)] = 1;
        auto batch = llama_batch_get_one(tokens.data(), n);
        batch.logits = selected.data();
        if (llama_decode(context, batch) != 0) return stopped() ? cancelled : failure;
        std::vector<float> mean(static_cast<size_t>(dimensions), 0.0f);
        for (int32_t i = first; i < n; ++i) {
            if (stopped()) return cancelled;
            const float *row = llama_get_embeddings_ith(context, i);
            if (!row) return failure;
            for (int32_t j = 0; j < dimensions; ++j) {
                if (!std::isfinite(row[j])) return failure;
                mean[static_cast<size_t>(j)] += row[j];
            }
        }
        float squares = 0.0f;
        for (float &value : mean) {
            value /= static_cast<float>(n - first);
            squares += value * value;
        }
        const float rms = std::max(std::sqrt(squares / static_cast<float>(dimensions)), 1.0e-8f);
        if (!std::isfinite(rms)) return failure;
        for (int32_t j = 0; j < dimensions; ++j) {
            const float value = mean[static_cast<size_t>(j)] / rms;
            if (!std::isfinite(value)) return failure;
            output[j] = value;
        }
        if (stopped()) return cancelled;
        *written = static_cast<size_t>(dimensions);
        return ok;
    } catch (...) { return failure; }
}

extern "C" int fdec_model_generate(void *handle, const uint8_t *input, size_t input_len,
                                  uint32_t max_tokens, uint8_t *output, size_t capacity, size_t *written, uint32_t *ended,
                                  ggml_abort_callback abort, void *abort_data) noexcept {
    if (!handle || !input || !output || !written || !ended || input_len == 0 || input_len > 16384 || capacity == 0 || capacity > 16384) return invalid_input;
    *written = 0;
    *ended = 0;
    try {
        auto *model = static_cast<Model *>(handle);
        if (max_tokens == 0 || max_tokens >= model->context_tokens) return invalid_input;
        std::vector<int32_t> tokens(model->context_tokens);
        size_t count = 0;
        int result = fdec_model_tokenize(handle, input, input_len, tokens.data(), tokens.size(), &count);
        if (result != ok) return result;
        if (count + max_tokens > model->context_tokens) return context_limit;
        auto *context = model->context.get();
        llama_set_abort_callback(context, abort, abort_data);
        AbortGuard guard{context};
        const auto stopped = [&]() { return abort && abort(abort_data); };
        if (stopped()) return cancelled;
        auto *memory = llama_get_memory(context);
        if (!memory) return invalid_model;
        llama_memory_clear(memory, true);
        if (llama_decode(context, llama_batch_get_one(tokens.data(), static_cast<int32_t>(count))) != 0) return stopped() ? cancelled : failure;
        std::unique_ptr<llama_sampler, SamplerDeleter> sampler(llama_sampler_init_greedy());
        if (!sampler) return failure;
        const auto *vocab = llama_model_get_vocab(model->model.get());
        size_t used = 0;
        for (uint32_t i = 0; i < max_tokens; ++i) {
            if (stopped()) return cancelled;
            const llama_token token = llama_sampler_sample(sampler.get(), context, -1);
            if (llama_vocab_is_eog(vocab, token)) { *ended = 1; break; }
            const int32_t n = llama_token_to_piece(vocab, token, reinterpret_cast<char *>(output + used),
                                                    static_cast<int32_t>(capacity - used), 0, false);
            if (n < 0) return output_limit;
            if (static_cast<size_t>(n) > capacity - used) return failure;
            used += static_cast<size_t>(n);
            if (i + 1 < max_tokens) {
                llama_token next = token;
                if (llama_decode(context, llama_batch_get_one(&next, 1)) != 0) return stopped() ? cancelled : failure;
            }
        }
        *written = used;
        return ok;
    } catch (...) { return failure; }
}
