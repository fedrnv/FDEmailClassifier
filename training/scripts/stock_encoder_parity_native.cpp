// CPU-only fixed-input diagnostic for the existing FDEC native shim.
// It does not create model admission or read a message corpus.
#include "llama.h"

#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <limits>
#include <locale>
#include <memory>
#include <string>
#include <vector>

extern "C" int fdec_model_open(const char *, uint32_t, uint32_t, int, void **) noexcept;
extern "C" void fdec_model_close(void *) noexcept;
extern "C" int fdec_model_security_features(void *, const uint8_t *, size_t, float *, size_t,
                                             size_t *, ggml_abort_callback, void *) noexcept;

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    std::string input;
    if (std::string(argv[2]) == "0") {
        input = R"({"body":"example","subject":"synthetic"})";
    } else if (std::string(argv[2]) == "1") {
        std::string body;
        for (int i = 0; i < 150; ++i) body += "alpha ";
        input = "{\"body\":\"" + body + "\",\"subject\":\"synthetic\"}";
    } else {
        return 2;
    }
    void *raw = nullptr;
    if (fdec_model_open(argv[1], 2048, 2, 0, &raw) != 0 || !raw) return 3;
    std::unique_ptr<void, decltype(&fdec_model_close)> model(raw, fdec_model_close);

    // The feature function uses llama_tokenize(..., add_special=false,
    // parse_special=true). Observe those exact options without loading a
    // second tensor copy; the Python side supplies only fixed safe strings.
    auto params = llama_model_default_params();
    params.vocab_only = true;
    std::unique_ptr<llama_model, decltype(&llama_model_free)> vocab_model(
        llama_model_load_from_file(argv[1], params), llama_model_free);
    if (!vocab_model) return 4;
    const llama_vocab *vocab = llama_model_get_vocab(vocab_model.get());
    if (!vocab) return 4;
    std::vector<llama_token> ids(2048);
    const int32_t count = llama_tokenize(vocab, input.data(), static_cast<int32_t>(input.size()),
                                         ids.data(), static_cast<int32_t>(ids.size()), false, true);
    if (count <= 0 || count > 2048) return 5;
    vocab_model.reset();

    std::vector<float> features(4096);
    size_t written = 0;
    if (fdec_model_security_features(model.get(), reinterpret_cast<const uint8_t *>(input.data()),
                                     input.size(), features.data(), features.size(), &written,
                                     nullptr, nullptr) != 0 || written != 1024) return 6;
    for (size_t i = 0; i < written; ++i) if (!std::isfinite(features[i])) return 7;

    std::cout.imbue(std::locale::classic());
    std::cout << "{\"tokens\":[";
    for (int32_t i = 0; i < count; ++i) std::cout << (i ? "," : "") << ids[static_cast<size_t>(i)];
    std::cout << "],\"features\":[" << std::setprecision(std::numeric_limits<float>::max_digits10);
    for (size_t i = 0; i < written; ++i) std::cout << (i ? "," : "") << features[i];
    std::cout << "]}\n";
    return std::cout ? 0 : 8;
}
