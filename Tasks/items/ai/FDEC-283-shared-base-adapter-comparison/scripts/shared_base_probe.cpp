// Closed CPU diagnostic; it does not invoke or change the Rust production guard.
#include <array>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <unistd.h>
#include "/root/fdec282-microbatch-20261205/source/crates/core/src/inference/native/shim.cpp"

namespace {
bool transfer(int fd, void *data, size_t len, bool output) {
    auto *p = static_cast<uint8_t *>(data);
    while (len) {
        const auto n = output ? write(fd, p, len) : read(fd, p, len);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return false;
        p += n;
        len -= static_cast<size_t>(n);
    }
    return true;
}
int number(const char *text) {
    char *end = nullptr;
    const long n = std::strtol(text, &end, 10);
    return end && *end == '\0' && n >= 3 && n <= 65535 ? static_cast<int>(n) : -1;
}
std::string descriptor(int fd, size_t limit) {
    uint32_t size = 0;
    if (!transfer(fd, &size, sizeof(size), false) || !size || size > limit) return {};
    std::string result(size, '\0');
    if (!transfer(fd, result.data(), size, false)) return {};
    return result;
}
struct AdapterDeleter { void operator()(llama_adapter_lora *p) const { if (p) llama_adapter_lora_free(p); } };
using Adapter = std::unique_ptr<llama_adapter_lora, AdapterDeleter>;
using Context = std::unique_ptr<llama_context, ContextDeleter>;
std::unique_ptr<Model> open_model(const char *path) {
    void *handle = nullptr;
    if (std::strncmp(path, "/proc/self/fd/", 14) != 0 || fdec_model_open(path, 2048, 2, 0, &handle) != 0) return {};
    return std::unique_ptr<Model>(static_cast<Model *>(handle));
}
Adapter open_adapter(Model *model, const char *path) {
    if (std::strncmp(path, "/proc/self/fd/", 14) != 0) return {};
    return Adapter(llama_adapter_lora_init(model->model.get(), path));
}
Context make_context(Model *model, llama_adapter_lora *adapter) {
    auto cp = llama_context_default_params();
    cp.offload_kqv = false; cp.n_ctx = 2048; cp.n_batch = 2048; cp.n_ubatch = 2048;
    cp.n_threads = 2; cp.n_threads_batch = 2;
    Context context(llama_init_from_model(model->model.get(), cp));
    if (!context || llama_n_ctx(context.get()) < 2048 || llama_n_batch(context.get()) < 2048) return {};
    float scale = 1.0f;
    if (llama_set_adapters_lora(context.get(), &adapter, 1, &scale) != 0) return {};
    return context;
}
std::vector<float> technical_logits(Model *model, Context *context) {
    if (context) model->context.swap(*context);
    constexpr char input[] = "alpha beta gamma delta epsilon zeta eta theta";
    std::array<int32_t, 2048> tokens{}; size_t written = 0;
    int status = fdec_model_tokenize(model, reinterpret_cast<const uint8_t *>(input), sizeof(input)-1,
                                     tokens.data(), tokens.size(), &written);
    auto *memory = llama_get_memory(model->context.get());
    if (!status && memory && written > 1) {
        llama_memory_clear(memory, true);
        status = llama_decode(model->context.get(), llama_batch_get_one(tokens.data(), static_cast<int32_t>(written)));
    } else {
        status = failure;
    }
    const int32_t count = llama_vocab_n_tokens(llama_model_get_vocab(model->model.get()));
    const float *values = status == 0 ? llama_get_logits_ith(model->context.get(), -1) : nullptr;
    std::vector<float> result;
    if (values && count > 0 && count <= 200000) result.assign(values, values + count);
    if (context) model->context.swap(*context);
    return result;
}
double max_difference(const std::vector<float> &a, const std::vector<float> &b) {
    if (a.empty() || a.size() != b.size()) return -1;
    double maximum = 0;
    for (size_t i = 0; i < a.size(); ++i) {
        if (!std::isfinite(a[i]) || !std::isfinite(b[i])) return -1;
        maximum = std::max(maximum, std::abs(static_cast<double>(a[i]) - b[i]));
    }
    return maximum;
}
bool technical_adapter_effect(Model *model, Context &a, Context &b) {
    const auto base = technical_logits(model, nullptr);
    const auto first = technical_logits(model, &a);
    const auto second = technical_logits(model, &b);
    const auto first_again = technical_logits(model, &a);
    const auto second_again = technical_logits(model, &b);
    const auto base_again = technical_logits(model, nullptr);
    const double x = max_difference(base, first), y = max_difference(base, second), z = max_difference(first, second);
    const double ar = max_difference(first, first_again), br = max_difference(second, second_again), cr = max_difference(base, base_again);
    return x > 1e-6 && y > 1e-6 && z > 1e-6 && ar >= 0 && ar < 1e-5 && br >= 0 && br < 1e-5 && cr >= 0 && cr < 1e-5;
}
bool generation(Model *model, Context *context, int out, const std::string &system, const std::string &message,
                uint32_t sample, uint32_t role, uint32_t iteration) {
    if (context) model->context.swap(*context);
    const std::string prefix = "<|im_start|>system\n" + system + "<|im_end|>\n<|im_start|>user\n";
    const std::string prompt = prefix + message + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
    std::array<uint8_t, 16384> bytes{};
    size_t written = 0; uint32_t ended = 0;
    const auto start = std::chrono::steady_clock::now();
    int32_t code = fdec_model_validate_untrusted_span(model, reinterpret_cast<const uint8_t *>(prompt.data()),
        prompt.size(), prefix.size(), prefix.size() + message.size(), 1, nullptr, nullptr);
    if (!code) code = fdec_model_generate(model, reinterpret_cast<const uint8_t *>(prompt.data()),
        prompt.size(), 512, bytes.data(), bytes.size(), &written, &ended, nullptr, nullptr);
    const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    if (context) model->context.swap(*context);
    if (written > bytes.size() || elapsed < 0) return false;
    const uint32_t length = static_cast<uint32_t>(written); const uint64_t micros = static_cast<uint64_t>(elapsed);
    return transfer(out, &sample, 4, true) && transfer(out, &role, 4, true) && transfer(out, &iteration, 4, true) &&
           transfer(out, &code, 4, true) && transfer(out, &ended, 4, true) && transfer(out, const_cast<uint32_t *>(&length), 4, true) &&
           transfer(out, const_cast<uint64_t *>(&micros), 8, true) && transfer(out, bytes.data(), length, true);
}
bool security(Model *model, int out, const std::string &message, uint32_t phase) {
    std::array<float, 4096> features{}; size_t written = 0;
    int32_t code = fdec_model_validate_untrusted_span(model, reinterpret_cast<const uint8_t *>(message.data()),
        message.size(), 0, message.size(), 0, nullptr, nullptr);
    if (!code) code = fdec_model_security_features(model, reinterpret_cast<const uint8_t *>(message.data()),
        message.size(), features.data(), features.size(), &written, nullptr, nullptr);
    if (written > features.size()) return false;
    uint32_t size = static_cast<uint32_t>(written);
    return transfer(out, &phase, 4, true) && transfer(out, &code, 4, true) && transfer(out, &size, 4, true) &&
           transfer(out, features.data(), size * sizeof(float), true);
}
}

// argv: mode, base, provider A/adapter A, provider B/adapter B, corpus fd, prompt fd, result fd.
int main(int argc, char **argv) {
    const auto started = std::chrono::steady_clock::now();
    if (argc != 8 || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__ ||
        (std::strcmp(argv[1], "shared") && std::strcmp(argv[1], "separate") && std::strcmp(argv[1], "technical-shared"))) return 2;
    const int corpus = number(argv[5]), systemfd = number(argv[6]), output = number(argv[7]);
    if (corpus < 0 || systemfd < 0 || output < 0 || corpus == systemfd || corpus == output || systemfd == output) return 2;
    const bool technical_shared = std::strcmp(argv[1], "technical-shared") == 0;
    const bool shared_mode = std::strcmp(argv[1], "shared") == 0 || technical_shared;
    auto base = open_model(argv[2]);
    if (!base) return 3;
    Adapter a, b;
    std::unique_ptr<Model> first, second;
    Context ca, cb;
    if (shared_mode) {
        a = open_adapter(base.get(), argv[3]); b = open_adapter(base.get(), argv[4]);
        if (!a || !b) return 4;
        ca = make_context(base.get(), a.get()); cb = make_context(base.get(), b.get());
        if (!ca || !cb) return 5;
        if (technical_shared && !technical_adapter_effect(base.get(), ca, cb)) return 10;
    } else {
        first = open_model(argv[3]); second = open_model(argv[4]);
        if (!first || !second) return 4;
    }
    const std::string system = descriptor(systemfd, 8192);
    uint32_t count = 0;
    if (system.empty() || !transfer(corpus, &count, sizeof(count), false) || count != 24) return 6;
    std::array<std::string, 24> messages;
    for (auto &message : messages) { message = descriptor(corpus, 8192); if (message.empty()) return 6; }
    char trailing = 0; if (read(corpus, &trailing, 1) != 0 || read(systemfd, &trailing, 1) != 0) return 6;
    std::array<char, 8> marker{'F','D','L','O','R','A','1','\0'};
    const auto startup = std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-started).count();
    if (startup < 0) return 7;
    uint64_t startup_us = static_cast<uint64_t>(startup);
    if (!transfer(output, marker.data(), marker.size(), true) || !transfer(output, &startup_us, 8, true) ||
        !security(base.get(), output, messages[0], 0)) return 7;
    for (uint32_t i = 0; i < count; ++i) {
        if (!generation(shared_mode ? base.get() : first.get(), shared_mode ? &ca : nullptr, output, system, messages[i], i, 0, 0) ||
            !generation(shared_mode ? base.get() : second.get(), shared_mode ? &cb : nullptr, output, system, messages[i], i, 1, 0)) return 8;
    }
    // Both A-B-A and B-A-B are checked against the first two results for sample 0.
    for (uint32_t role : {0u, 1u, 0u, 1u}) {
        if (!generation(shared_mode ? base.get() : (role ? second.get() : first.get()),
                        shared_mode ? (role ? &cb : &ca) : nullptr, output, system, messages[0], 0, role, 1)) return 8;
    }
    if (!security(base.get(), output, messages[0], 1)) return 9;
    return 0;
}
