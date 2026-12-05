/* Test-only Linux interposer. Never linked into or shipped with the SDK. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <execinfo.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static atomic_flag stopped = ATOMIC_FLAG_INIT;
static _Thread_local int inspecting;

static int in_loader(void) {
    const char *module = getenv("FDEC_TEST_BARRIER_MODULE");
    const char *ranges = getenv("FDEC_TEST_BARRIER_RANGES");
    void *frames[64];
    if (!module || !ranges) return 0;
    int count = backtrace(frames, 64);
    for (int i = 0; i < count; ++i) {
        Dl_info info;
        if (!dladdr(frames[i], &info) || !info.dli_fname || strcmp(info.dli_fname, module)) continue;
        uintptr_t offset = (uintptr_t)frames[i] - (uintptr_t)info.dli_fbase;
        const char *cursor = ranges;
        while (*cursor) {
            char *end;
            unsigned long long first = strtoull(cursor, &end, 16);
            if (end == cursor || *end != '-') return 0;
            cursor = end + 1;
            unsigned long long last = strtoull(cursor, &end, 16);
            if (end == cursor || (*end && *end != ',')) return 0;
            if (offset >= first && offset < last) return 1;
            cursor = *end ? end + 1 : end;
        }
    }
    return 0;
}

static void barrier(const char *path) {
    char name[16] = {0};
    const char *ready = getenv("FDEC_TEST_BARRIER_READY_FD");
    const char *release = getenv("FDEC_TEST_BARRIER_RELEASE_FD");
    if (inspecting || !path || strncmp(path, "/proc/self/fd/", 14) || !ready || !release ||
        syscall(SYS_gettid) == getpid() || pthread_getname_np(pthread_self(), name, sizeof(name)) ||
        strcmp(name, "fdec-selected")) return;
    inspecting = 1;
    int matched = in_loader();
    if (matched && !atomic_flag_test_and_set_explicit(&stopped, memory_order_acq_rel)) {
        int ready_fd = atoi(ready), release_fd = atoi(release);
        struct timespec now;
        unsigned char marker[9] = {'N'};
        char value;
        if (clock_gettime(CLOCK_MONOTONIC, &now)) { inspecting = 0; return; }
        uint64_t nanos = (uint64_t)now.tv_sec * 1000000000ULL + (uint64_t)now.tv_nsec;
        for (int i = 8; i > 0; --i) { marker[i] = (unsigned char)nanos; nanos >>= 8; }
        if (syscall(SYS_write, ready_fd, marker, sizeof(marker)) == (long)sizeof(marker)) {
            while (syscall(SYS_read, release_fd, &value, 1) < 0 && errno == EINTR) {}
        }
    }
    inspecting = 0;
}

FILE *fopen(const char *path, const char *mode) {
    FILE *(*next)(const char *, const char *) = dlsym(RTLD_NEXT, "fopen");
    if (!next) return NULL;
    barrier(path);
    return next(path, mode);
}

FILE *fopen64(const char *path, const char *mode) {
    FILE *(*next)(const char *, const char *) = dlsym(RTLD_NEXT, "fopen64");
    if (!next) return NULL;
    barrier(path);
    return next(path, mode);
}
