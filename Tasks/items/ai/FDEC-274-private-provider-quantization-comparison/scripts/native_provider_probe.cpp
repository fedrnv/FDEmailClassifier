// Closed diagnostic only; does not execute the guarded SDK classification path.
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unistd.h>

extern "C" int fdec_model_open(const char *, uint32_t, uint32_t, int, void **) noexcept;
extern "C" void fdec_model_close(void *) noexcept;
extern "C" int fdec_model_generate(void *, const uint8_t *, size_t, uint32_t, uint8_t *, size_t,
                                    size_t *, uint32_t *, bool (*)(void *), void *) noexcept;

static bool transfer(int fd, void *data, size_t length, bool writing) {
    auto *p = static_cast<uint8_t *>(data);
    while (length) {
        const auto n = writing ? write(fd, p, length) : read(fd, p, length);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) return false;
        p += n;
        length -= static_cast<size_t>(n);
    }
    return true;
}

static int parse_fd(const char *text) {
    char *end = nullptr;
    const long n = std::strtol(text, &end, 10);
    return end && *end == '\0' && n >= 3 && n <= 65535 ? static_cast<int>(n) : -1;
}

int main(int argc, char **argv) {
    if (argc != 6 || std::strncmp(argv[1], "/proc/self/fd/", 14) != 0 ||
        __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__) return 2;
    const int output = parse_fd(argv[2]), corpus = parse_fd(argv[3]), system = parse_fd(argv[4]);
    if (output < 0 || corpus < 0 || system < 0 || output == corpus || output == system || corpus == system) return 2;
    const bool technical = std::strcmp(argv[5], "technical") == 0;
    if (!technical && std::strcmp(argv[5], "selected") != 0) return 2;
    std::string system_text;
    std::array<char, 4096> buf{};
    while (true) {
        const auto n = read(system, buf.data(), buf.size());
        if (n < 0 && errno == EINTR) continue;
        if (n < 0) return 2;
        if (n == 0) break;
        system_text.append(buf.data(), static_cast<size_t>(n));
        if (system_text.size() > 8192) return 2;
    }
    if (system_text.empty()) return 2;
    std::array<char, 8> marker{};
    uint32_t count = 0;
    if (!transfer(corpus, marker.data(), marker.size(), false) ||
        marker != std::array<char, 8>{'F','D','C','O','R','0','1','\0'} ||
        !transfer(corpus, &count, sizeof(count), false) || count != 16) return 2;
    void *model = nullptr;
    if (fdec_model_open(argv[1], 2048, 2, 0, &model) != 0 || !model) return 3;
    struct Close { void *p; ~Close() { fdec_model_close(p); } } close{model};
    std::array<char, 8> output_marker{'F','D','G','E','N','0','1','\0'};
    const uint32_t output_count = technical ? 1 : count;
    uint32_t saved_count = output_count;
    if (!transfer(output, output_marker.data(), output_marker.size(), true) ||
        !transfer(output, &saved_count, sizeof(saved_count), true)) return 4;
    for (uint32_t i = 0; i < output_count; ++i) {
        uint32_t length = 0;
        if (!transfer(corpus, &length, sizeof(length), false) || length == 0 || length > 8192) return 2;
        std::string input(length, '\0');
        if (!transfer(corpus, input.data(), input.size(), false)) return 2;
        const std::string prompt = "<|im_start|>system\n" + system_text +
            "<|im_end|>\n<|im_start|>user\n" + input +
            "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n";
        std::array<uint8_t, 16384> result{};
        size_t written = 0;
        uint32_t ended = 0;
        const int32_t code = fdec_model_generate(model, reinterpret_cast<const uint8_t *>(prompt.data()),
            prompt.size(), 512, result.data(), result.size(), &written, &ended, nullptr, nullptr);
        if (written > result.size()) return 5;
        uint32_t size = static_cast<uint32_t>(written);
        int32_t saved_code = code;
        if (!transfer(output, &saved_code, sizeof(saved_code), true) ||
            !transfer(output, &ended, sizeof(ended), true) || !transfer(output, &size, sizeof(size), true) ||
            !transfer(output, result.data(), size, true)) return 4;
    }
    if (!technical) {
        char trailing = 0;
        if (read(corpus, &trailing, 1) != 0) return 2;
    }
    return 0;
}
