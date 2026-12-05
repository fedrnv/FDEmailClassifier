// Closed synthetic diagnostic: this is not the guarded SDK classification path.
#include <array>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unistd.h>

extern "C" int fdec_model_open(const char *, uint32_t, uint32_t, int, void **) noexcept;
extern "C" void fdec_model_close(void *) noexcept;
extern "C" int fdec_model_security_features(void *, const uint8_t *, size_t,
                                               float *, size_t, size_t *,
                                               bool (*)(void *), void *) noexcept;

static bool write_all(int fd, const void *input, size_t length) {
    auto *bytes = static_cast<const uint8_t *>(input);
    while (length) {
        const auto count = write(fd, bytes, length);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return false;
        bytes += count;
        length -= static_cast<size_t>(count);
    }
    return true;
}

static bool read_all(int fd, void *output, size_t length) {
    auto *bytes = static_cast<uint8_t *>(output);
    while (length) {
        const auto count = read(fd, bytes, length);
        if (count < 0 && errno == EINTR) continue;
        if (count <= 0) return false;
        bytes += count;
        length -= static_cast<size_t>(count);
    }
    return true;
}

int main(int argc, char **argv) {
    if (argc != 5 || std::strncmp(argv[1], "/proc/self/fd/", 14) != 0 ||
        sizeof(float) != 4 || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__) return 2;
    char *end = nullptr;
    const long output = std::strtol(argv[2], &end, 10);
    if (!end || *end || output < 3 || output > 65535) return 2;
    end = nullptr;
    const long corpus = std::strtol(argv[3], &end, 10);
    if (!end || *end || corpus < 3 || corpus > 65535 || corpus == output) return 2;
    void *model = nullptr;
    if (fdec_model_open(argv[1], 2048, 2, 0, &model) != 0 || !model) return 3;
    struct Close { void *p; ~Close() { fdec_model_close(p); } } close{model};
    constexpr std::array<char, 8> magic = {'F','D','S','E','C','0','1','\0'};
    constexpr std::array<char, 8> corpus_magic = {'F','D','C','O','R','0','1','\0'};
    std::array<char, 8> actual_magic{};
    uint32_t count = 0;
    if (!read_all(static_cast<int>(corpus), actual_magic.data(), actual_magic.size()) ||
        actual_magic != corpus_magic || !read_all(static_cast<int>(corpus), &count, sizeof(count)) ||
        count != 24) return 2;
    const uint32_t dimension = std::strcmp(argv[4], "technical") == 0 ? 32 :
                               std::strcmp(argv[4], "selected") == 0 ? 1024 : 0;
    if (!dimension) return 2;
    const int fd = static_cast<int>(output);
    if (!write_all(fd, magic.data(), magic.size()) || !write_all(fd, &count, sizeof(count)) ||
        !write_all(fd, &dimension, sizeof(dimension))) return 4;
    for (uint32_t i = 0; i < count; ++i) {
        uint32_t length = 0;
        if (!read_all(static_cast<int>(corpus), &length, sizeof(length)) || length == 0 || length > 16384) return 2;
        std::string input(length, '\0');
        if (!read_all(static_cast<int>(corpus), input.data(), input.size())) return 2;
        std::array<float, 4096> features{};
        size_t written = 0;
        if (fdec_model_security_features(model, reinterpret_cast<const uint8_t *>(input.data()),
                                         input.size(), features.data(), features.size(), &written,
                                         nullptr, nullptr) != 0 || written != dimension) return 5;
        for (size_t j = 0; j < dimension; ++j) if (!std::isfinite(features[j])) return 6;
        if (!write_all(fd, features.data(), dimension * sizeof(float))) return 4;
    }
    char trailing = 0;
    if (read(static_cast<int>(corpus), &trailing, 1) != 0) return 2;
    return 0;
}
