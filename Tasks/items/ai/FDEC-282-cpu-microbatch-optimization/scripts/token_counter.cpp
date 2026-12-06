// Private diagnostic: count tokens after validating the exact untrusted span.
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unistd.h>
// Diagnostic-only inclusion exposes the exact security tokenizer options in
// this translation unit; the production adapter and its ABI are not changed.
#include "source/crates/core/src/inference/native/shim.cpp"
static bool read_all(int fd, void *target, size_t length) {
    auto *p=static_cast<uint8_t *>(target);
    while (length) {
        const auto n=read(fd,p,length);
        if (n<0 && errno==EINTR) continue;
        if (n<=0) return false;
        p+=n; length-=static_cast<size_t>(n);
    }
    return true;
}
int main(int argc,char **argv) {
    if (__BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__) return 2;
    if (argc!=4 || std::strncmp(argv[1],"/proc/self/fd/",14)!=0 ||
        (std::strcmp(argv[3],"general")!=0 && std::strcmp(argv[3],"security")!=0)) return 2;
    char *end=nullptr; const long fd=std::strtol(argv[2],&end,10);
    if (!end || *end || fd<3 || fd>65535) return 2;
    std::array<uint32_t,3> header{};
    if (!read_all(static_cast<int>(fd),header.data(),sizeof(header)) || header[0]==0 || header[0]>16384 ||
        header[1]>=header[2] || header[2]>header[0]) return 2;
    std::string input(header[0],'\0');
    if (!read_all(static_cast<int>(fd),input.data(),input.size())) return 2;
    char extra=0; if (read(static_cast<int>(fd),&extra,1)!=0) return 2;
    void *model=nullptr;
    if (fdec_model_open(argv[1],2048,2,0,&model)!=0 || !model) return 3;
    struct Close { void *p; ~Close() { fdec_model_close(p); } } close{model};
    const int general=std::strcmp(argv[3],"general")==0 ? 1 : 0;
    if (fdec_model_validate_untrusted_span(model,reinterpret_cast<const uint8_t *>(input.data()),input.size(),
                                          header[1],header[2],general,nullptr,nullptr)!=0) return 4;
    std::array<int32_t,2048> tokens{}; size_t written=0;
    if (general) {
        if (fdec_model_tokenize(model,reinterpret_cast<const uint8_t *>(input.data()),input.size(),
                                tokens.data(),tokens.size(),&written)!=0) return 5;
    } else {
        const auto *vocab=llama_model_get_vocab(static_cast<Model *>(model)->model.get());
        if (!vocab) return 5;
        const int32_t count=llama_tokenize(vocab,input.data(),static_cast<int32_t>(input.size()),
                                           tokens.data(),static_cast<int32_t>(tokens.size()),false,true);
        if (count<=0) return 5;
        written=static_cast<size_t>(count);
    }
    if (written<=512 || written>2048) return 5;
    if (general && written+512>2048) return 6;
    return std::printf("%zu\n",written)>0 ? 0 : 7;
}
