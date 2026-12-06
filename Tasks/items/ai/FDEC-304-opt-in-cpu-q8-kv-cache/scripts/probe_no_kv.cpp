// Technical-only positive control for the generated, all-zero BERT fixture.
#include "llama.h"
#include <cstdio>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    llama_backend_init();
    auto params = llama_model_default_params();
    params.n_gpu_layers = 0;
    llama_model *model = llama_model_load_from_file(argv[1], params);
    if (!model) return 3;
    auto cp = llama_context_default_params();
    cp.n_ctx = 512;
    cp.n_batch = 512;
    cp.n_ubatch = 512;
    cp.n_threads = 2;
    cp.n_threads_batch = 2;
    cp.offload_kqv = false;
    llama_context *context = llama_init_from_model(model, cp);
    if (!context) { llama_model_free(model); return 4; }
    const bool no_kv = llama_get_memory(context) == nullptr;
    std::printf("technical BERT default context: %s\n", no_kv ? "no KV memory" : "unexpected KV memory");
    llama_free(context);
    llama_model_free(model);
    llama_backend_free();
    return no_kv ? 0 : 5;
}
