/* Copyright 2026 FDEmailClassifier contributors
 * SPDX-License-Identifier: Apache-2.0 */
#include "fdemailclassifier.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if defined(_WIN32) && !defined(FDEC_ENABLE_SYNTHETIC_FIXTURES)
#include <windows.h>
#endif

#define CHECK(expression) do { if (!(expression)) { \
    fprintf(stderr, "C ABI check failed at line %d: %s\n", __LINE__, #expression); \
    return 1; } } while (0)

_Static_assert(sizeof(FdecHandle) == 8, "handle width");
_Static_assert(sizeof(FdecStatus) == 4, "status width");

int main(int argc, char **argv) {
    (void)argc;
    (void)argv;
    FdecHandle invalid = 123;
    CHECK(fdec_v1_abi_version() == 1);
    CHECK(strcmp(fdec_v1_status_message(FDEC_CANCELLED), "request cancelled") == 0);
    CHECK(strcmp(fdec_v1_status_message(-1), "unknown status") == 0);
    CHECK(fdec_v1_handle_free(0) == FDEC_OK);
    CHECK(fdec_v1_handle_free(UINT64_MAX) == FDEC_INVALID_HANDLE);
    CHECK(fdec_v1_request_wait(UINT64_MAX, &invalid) == FDEC_INVALID_HANDLE);
    CHECK(invalid == 0);
    CHECK(fdec_v1_request_wait(0, NULL) == FDEC_INVALID_ARGUMENT);

#ifdef FDEC_ENABLE_SYNTHETIC_FIXTURES
    FdecHandle session = 0, request = 0, result = 0;
    const uint8_t subject[] = "Synthetic subject";
    const uint8_t body[] = "Synthetic body";
    const uint8_t mime[] = "Subject: Synthetic subject\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nSynthetic body";
    const uint8_t invalid_utf8[] = {255};
    if (argc == 2 && strcmp(argv[1], "--cancel") == 0) {
        CHECK(fdec_test_v1_session_create(1, &session) == FDEC_OK);
        CHECK(fdec_v1_submit_fields(session, subject, sizeof(subject)-1, body, sizeof(body)-1, 0, 1, &request) == FDEC_OK);
        CHECK(fdec_v1_request_cancel(request) == FDEC_OK);
        result = 99;
        CHECK(fdec_v1_request_wait(request, &result) == FDEC_CANCELLED);
        CHECK(result == 0);
        CHECK(fdec_v1_handle_free(request) == FDEC_OK);
        CHECK(fdec_v1_handle_free(session) == FDEC_OK);
        puts("C ABI v1 synthetic DLL cancellation: PASS");
        return 0;
    }
    CHECK(fdec_test_v1_session_create(2, &session) == FDEC_INVALID_ARGUMENT);
    CHECK(session == 0);
    CHECK(fdec_test_v1_session_create(0, &session) == FDEC_OK);
    if (argc == 2 && strcmp(argv[1], "--quota") == 0) {
        FdecHandle requests[128];
        for (size_t i = 0; i < 128; ++i) {
            CHECK(fdec_v1_submit_fields(session, subject, sizeof(subject)-1, body, sizeof(body)-1, 0, 1, &requests[i]) == FDEC_OK);
            CHECK(fdec_v1_request_wait(requests[i], &result) == FDEC_OK);
            CHECK(fdec_v1_handle_free(result) == FDEC_OK);
        }
        request = 99;
        CHECK(fdec_v1_submit_fields(session, subject, sizeof(subject)-1, body, sizeof(body)-1, 0, 1, &request) == FDEC_RESOURCE_LIMIT);
        CHECK(request == 0);
        for (size_t i = 0; i < 128; ++i) { CHECK(fdec_v1_handle_free(requests[i]) == FDEC_OK); }
        CHECK(fdec_v1_handle_free(session) == FDEC_OK);
        puts("C ABI v1 synthetic DLL request quota: PASS");
        return 0;
    }
    CHECK(fdec_v1_submit_fields(session, NULL, 1, body, sizeof(body)-1, 0, 1, &request) == FDEC_INVALID_ARGUMENT);
    CHECK(request == 0);
    CHECK(fdec_v1_submit_fields(session, invalid_utf8, 1, body, sizeof(body)-1, 0, 1, &request) == FDEC_INVALID_INPUT);
    CHECK(fdec_v1_submit_fields(session, subject, sizeof(subject)-1, body, sizeof(body)-1, 0, 0, &request) == FDEC_INVALID_LIMITS);
    CHECK(fdec_v1_submit_fields(session, subject, SIZE_MAX, body, sizeof(body)-1, 0, 1, &request) == FDEC_INVALID_INPUT);
    CHECK(fdec_v1_submit_fields(session, subject, sizeof(subject)-1, body, sizeof(body)-1, 0, 1, &request) == FDEC_OK);
    CHECK(fdec_v1_request_wait(request, &result) == FDEC_OK);
    FdecHandle duplicate = 99;
    CHECK(fdec_v1_request_wait(request, &duplicate) == FDEC_CONSUMED);
    CHECK(duplicate == 0);
    size_t size = 0, written = 0;
    CHECK(fdec_v1_result_size(result, &size) == FDEC_OK);
    CHECK(size > 0 && size < 4096);
    uint8_t small[2] = {0xA5, 0xA5};
    CHECK(fdec_v1_result_copy_json(result, small, sizeof(small), &written) == FDEC_BUFFER_TOO_SMALL);
    CHECK(written == size && small[0] == 0xA5 && small[1] == 0xA5);
    CHECK(fdec_v1_result_copy_json(result, NULL, size, &written) == FDEC_INVALID_ARGUMENT);
    CHECK(written == 0);
    uint8_t *json = (uint8_t *)malloc(size + 1);
    CHECK(json != NULL);
    CHECK(fdec_v1_result_copy_json(result, json, size, &written) == FDEC_OK);
    CHECK(written == size);
    json[size] = 0; /* The ABI returns exact bytes, without a terminator. */
    CHECK(strstr((const char *)json, "\"schema_version\":\"1\"") != NULL);
    CHECK(strstr((const char *)json, "\"topics\":[\"finance\"]") != NULL);
    free(json);
    CHECK(fdec_v1_request_cancel(result) == FDEC_INVALID_HANDLE);
    CHECK(fdec_v1_handle_free(result) == FDEC_OK);
    CHECK(fdec_v1_handle_free(result) == FDEC_INVALID_HANDLE);
    CHECK(fdec_v1_handle_free(request) == FDEC_OK);
    CHECK(fdec_v1_submit_mime(session, mime, sizeof(mime)-1, 1, &request) == FDEC_OK);
    CHECK(fdec_v1_request_wait(request, &result) == FDEC_OK);
    CHECK(fdec_v1_handle_free(request) == FDEC_OK);
    CHECK(fdec_v1_handle_free(result) == FDEC_OK);
    CHECK(fdec_v1_handle_free(session) == FDEC_OK);

    puts("C ABI v1 synthetic DLL consumer: PASS");
#else
#if defined(_WIN32)
    HMODULE library = GetModuleHandleA("fdemailclassifier_ffi.dll");
    CHECK(library != NULL);
    CHECK(GetProcAddress(library, "fdec_test_v1_session_create") == NULL);
#endif
    puts("C ABI v1 default DLL consumer: PASS (no fixture constructor)");
#endif
    return 0;
}
