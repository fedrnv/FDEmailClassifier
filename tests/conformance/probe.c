/* Copyright 2026 FDEmailClassifier contributors
 * SPDX-License-Identifier: Apache-2.0 */
#include "fdemailclassifier.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(condition) do { if (!(condition)) {     fprintf(stderr, "C conformance failed at line %d: %s\n", __LINE__, #condition);     exit(EXIT_FAILURE); } } while (0)

static FdecStatus submit(FdecHandle session, const char *subject, const char *body,
                         uint32_t attempts, FdecHandle *request) {
    return fdec_v1_submit_fields(session, (const uint8_t *)subject, strlen(subject),
                                (const uint8_t *)body, strlen(body), 0, attempts, request);
}

static void print_result(FdecHandle session, const char *subject, const char *body) {
    FdecHandle request = 0, result = 0;
    size_t size = 0, written = 0;
    CHECK(submit(session, subject, body, 1, &request) == FDEC_OK);
    CHECK(fdec_v1_request_wait(request, &result) == FDEC_OK);
    CHECK(fdec_v1_result_size(result, &size) == FDEC_OK && size > 0);
    uint8_t *json = malloc(size);
    CHECK(json != NULL);
    CHECK(fdec_v1_result_copy_json(result, json, size, &written) == FDEC_OK);
    CHECK(written == size && fwrite(json, 1, written, stdout) == written);
    putchar('\n');
    free(json);
    CHECK(fdec_v1_handle_free(result) == FDEC_OK);
    CHECK(fdec_v1_handle_free(request) == FDEC_OK);
}

int main(int argc, char **argv) {
    CHECK(argc == 6 && strcmp(argv[4], "0") == 0 && fdec_v1_abi_version() == 1);
    const char *subject = argv[1], *body = argv[2], *missing_body = argv[3];
    FdecHandle session = 0;
    if (strcmp(argv[5], "cancel") == 0) {
        FdecHandle request = 0;
        CHECK(fdec_test_v1_session_create(1, &session) == FDEC_OK);
        CHECK(submit(session, subject, body, 1, &request) == FDEC_OK);
        CHECK(fdec_v1_request_cancel(request) == FDEC_OK);
        FdecHandle result = UINT64_MAX;
        FdecStatus cancelled = fdec_v1_request_wait(request, &result);
        CHECK(cancelled != FDEC_OK && result == 0);
        printf("%d\n", cancelled);
        CHECK(fdec_v1_handle_free(request) == FDEC_OK);
        CHECK(fdec_v1_handle_free(session) == FDEC_OK);
        return EXIT_SUCCESS;
    }
    CHECK(strcmp(argv[5], "classify") == 0);
    CHECK(fdec_test_v1_session_create(0, &session) == FDEC_OK);
    print_result(session, subject, body);

    FdecHandle request = UINT64_MAX;
    FdecStatus invalid = submit(session, subject, body, 0, &request);
    CHECK(invalid != FDEC_OK && request == 0);
    printf("%d\n", invalid);
    print_result(session, subject, body);

    request = UINT64_MAX;
    FdecStatus missing = submit(session, subject, missing_body, 1, &request);
    CHECK(missing != FDEC_OK && request == 0);
    printf("%d\n", missing);
    print_result(session, subject, body);

    CHECK(fdec_v1_handle_free(session) == FDEC_OK);
}
