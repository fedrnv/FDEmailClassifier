// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
#include "llama.h"

#include <cstddef>
#include <cstdint>
#include <limits>
#include <memory>
#include <mutex>
#include <new>
#include <vector>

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
struct Model {
    std::unique_ptr<llama_model, ModelDeleter> model;
    std::unique_ptr<llama_context, ContextDeleter> context;
    uint32_t context_tokens;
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
std::once_flag initialized;
void discard_log(ggml_log_level, const char *, void *) {}
void initialize() { std::call_once(initialized, [] { llama_log_set(discard_log, nullptr); llama_backend_init(); }); }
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
        if (!model->model || llama_model_has_encoder(model->model.get()) || !llama_model_has_decoder(model->model.get())) return invalid_model;
        auto cp = llama_context_default_params();
        cp.offload_kqv = gpu != 0;
        cp.n_ctx = context_tokens;
        cp.n_batch = context_tokens;
        cp.n_ubatch = context_tokens;
        cp.n_threads = static_cast<int32_t>(threads);
        cp.n_threads_batch = static_cast<int32_t>(threads);
        model->context.reset(llama_init_from_model(model->model.get(), cp));
        if (!model->context || llama_n_ctx(model->context.get()) < context_tokens || llama_n_batch(model->context.get()) < context_tokens) return invalid_model;
        model->context_tokens = context_tokens;
        *out = model.release();
        return ok;
    } catch (...) { return failure; }
}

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
