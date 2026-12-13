/* Copyright 2026 FDEmailClassifier contributors
 * SPDX-License-Identifier: Apache-2.0 */
#include "fdemailclassifier.hpp"

#include <iostream>
#include <type_traits>

std::string classify(FdecHandle transferred_session, std::string_view subject,
                     std::string_view body);

namespace {

using fdec::v1::BodyFormat;
using fdec::v1::Error;
using fdec::v1::Request;
using fdec::v1::Result;
using fdec::v1::Session;

template <typename T>
constexpr bool owns_exclusively = !std::is_copy_constructible_v<T> &&
                                  !std::is_copy_assignable_v<T> &&
                                  std::is_nothrow_move_constructible_v<T> &&
                                  std::is_nothrow_move_assignable_v<T> &&
                                  std::is_nothrow_destructible_v<T>;

static_assert(owns_exclusively<Session>);
static_assert(owns_exclusively<Request>);
static_assert(owns_exclusively<Result>);

constexpr std::string_view subject = "Synthetic subject";
constexpr std::string_view body = "Synthetic body";
constexpr std::string_view mime =
    "Subject: Synthetic subject\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nSynthetic body";

void check(bool passed, const char* message) {
    if (!passed) {
        throw std::logic_error(message);
    }
}

template <typename Operation>
void expect_error(FdecStatus status, std::string_view message, Operation operation) {
    try {
        operation();
    } catch (const Error& error) {
        check(error.status() == status && error.what() == message, "unexpected status or message");
        return;
    }
    throw std::logic_error("operation did not throw the expected C++ exception");
}

void check_freed(FdecHandle handle) {
    check(handle != 0 && fdec_v1_handle_free(handle) == FDEC_INVALID_HANDLE,
          "a handle remained live outside its owner");
}

Session make_session(uint32_t blocked) {
    FdecHandle handle = 0;
    check(fdec_test_v1_session_create(blocked, &handle) == FDEC_OK, "fixture creation failed");
    return Session::adopt(handle);
}

void check_success_and_ownership() {
    FdecHandle session_handle = 0;
    FdecHandle request_handle = 0;
    FdecHandle result_handle = 0;
    {
        auto source = make_session(0);
        auto session = Session::adopt(source.release());
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] {
            (void)source.submit_fields(subject, body);
        });
        session_handle = session.native_handle();
        auto moved_session = std::move(session);
        session = std::move(moved_session);
        check(moved_session.native_handle() == 0, "move assignment must empty the source");

        expect_error(FDEC_INVALID_LIMITS, "invalid limits", [&] {
            (void)session.submit_fields(subject, body, BodyFormat::plain, 0);
        });
        expect_error(FDEC_INVALID_ARGUMENT, "invalid argument", [&] {
            (void)session.submit_fields(subject, body, static_cast<BodyFormat>(2));
        });
        const char invalid_utf8[] = "\xff";
        expect_error(FDEC_INVALID_INPUT, "invalid input", [&] {
            (void)session.submit_fields(std::string_view(invalid_utf8, 1), body);
        });

        auto request = session.submit_fields(subject, body);
        const FdecHandle replaced_request = request.native_handle();
        auto replaced_result = request.wait();
        const FdecHandle first_result_handle = replaced_result.native_handle();
        request = session.submit_mime(mime);
        check_freed(replaced_request);
        auto moved_request = std::move(request);
        request_handle = moved_request.native_handle();
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] { request.cancel(); });

        auto result = moved_request.wait();
        expect_error(FDEC_CONSUMED, "request already consumed", [&] { (void)moved_request.wait(); });
        auto moved_result = std::move(result);
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] { (void)result.json(); });
        replaced_result = std::move(moved_result);
        check_freed(first_result_handle);
        result_handle = replaced_result.native_handle();
        const auto json = replaced_result.json();
        check(json.find("\"schema_version\":\"1\"") != std::string::npos, "wrong JSON schema");
        check(json.find("\"topics\":[\"finance\"]") != std::string::npos, "wrong fixture result");
        check(json.find('\0') == std::string::npos, "unexpected JSON terminator");

        auto raw_request_owner = session.submit_fields(subject, body);
        const FdecHandle raw_request = raw_request_owner.release();
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] { (void)raw_request_owner.wait(); });
        FdecHandle raw_result = 0;
        check(fdec_v1_request_wait(raw_request, &raw_result) == FDEC_OK, "released request unusable");
        check(fdec_v1_handle_free(raw_result) == FDEC_OK, "released request result stayed live");
        check(fdec_v1_handle_free(raw_request) == FDEC_OK, "released request stayed live");

        check(moved_request.native_handle() == request_handle, "wait must retain the request owner");
        auto release_request = session.submit_fields(subject, body);
        auto release_result = release_request.wait();
        const FdecHandle raw_release_result = release_result.release();
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] { (void)release_result.json(); });
        size_t size = 0;
        check(fdec_v1_result_size(raw_release_result, &size) == FDEC_OK && size != 0,
              "released result unusable");
        check(fdec_v1_handle_free(raw_release_result) == FDEC_OK, "released result stayed live");
    }
    check_freed(result_handle);
    check_freed(request_handle);
    check_freed(session_handle);
    // The adoption precondition is a live session. The ABI detects stale
    // handles on first use because v1 has no non-mutating session query.
    auto stale = Session::adopt(session_handle);
    expect_error(FDEC_INVALID_HANDLE, "invalid handle", [&] { (void)stale.submit_mime(mime); });
}

void check_unwinding() {
    auto session = make_session(0);
    FdecHandle request_handle = 0;
    FdecHandle result_handle = 0;
    expect_error(FDEC_CONSUMED, "request already consumed", [&] {
        auto request = session.submit_fields(subject, body);
        request_handle = request.native_handle();
        auto result = request.wait();
        result_handle = result.native_handle();
        (void)request.wait();
    });
    check_freed(result_handle);
    check_freed(request_handle);
    check(!session.submit_mime(mime).wait().json().empty(), "session unusable after exception");
}

void check_cancellation() {
    auto session = make_session(1);
    auto request = session.submit_fields(subject, body);
    request.cancel();
    expect_error(FDEC_CANCELLED, "request cancelled", [&] { (void)request.wait(); });
}

void check_example() {
    auto session = make_session(0);
    check(classify(session.release(), subject, body).find("\"schema_version\":\"1\"") !=
              std::string::npos, "example did not return schema-v1 JSON");
}

} // namespace

int main(int argc, char** argv) {
    try {
        expect_error(FDEC_INVALID_HANDLE, "invalid handle", [] { (void)Session::adopt(0); });
        if (argc == 1) {
            check_success_and_ownership();
        } else if (argc == 2 && std::string_view(argv[1]) == "--unwind") {
            check_unwinding();
        } else if (argc == 2 && std::string_view(argv[1]) == "--cancel") {
            check_cancellation();
        } else if (argc == 2 && std::string_view(argv[1]) == "--example") {
            check_example();
        } else {
            throw std::logic_error("unexpected verification argument");
        }
        std::cout << "C++17 C ABI v1 consumer " << (argc == 1 ? "--ownership" : argv[1])
                  << " PASS\n";
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "C++17 C ABI v1 consumer failed: " << error.what() << '\n';
        return 1;
    }
}
