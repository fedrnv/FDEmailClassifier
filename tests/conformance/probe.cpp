// Copyright 2026 FDEmailClassifier contributors
// SPDX-License-Identifier: Apache-2.0
#include "fdemailclassifier.hpp"

#include <iostream>
#include <stdexcept>
#include <string_view>

using fdec::v1::BodyFormat;
using fdec::v1::Error;
using fdec::v1::Session;

static Session fixture(bool blocked) {
    FdecHandle handle = 0;
    if (fdec_test_v1_session_create(blocked, &handle) != FDEC_OK) {
        throw std::runtime_error("C++ fixture creation failed");
    }
    return Session::adopt(handle);
}

template <typename Operation>
static void print_error(Operation operation) {
    try {
        operation();
    } catch (const Error& error) {
        std::cout << error.status() << '\n';
        return;
    }
    throw std::logic_error("C++ conformance operation unexpectedly succeeded");
}

int main(int argc, char** argv) {
    if (argc != 6 || std::string_view(argv[4]) != "0") {
        return 1;
    }
    const std::string_view subject = argv[1], body = argv[2], missing_body = argv[3];
    const std::string_view scenario = argv[5];
    if (scenario == "cancel") {
        auto blocked = fixture(true);
        auto request = blocked.submit_fields(subject, body);
        request.cancel();
        print_error([&] { (void)request.wait(); });
        return 0;
    }
    if (scenario != "classify") {
        return 1;
    }
    auto live = fixture(false);
    const auto print_result = [&] {
        std::cout << live.submit_fields(subject, body).wait().json() << '\n';
    };
    print_result();
    print_error([&] { (void)live.submit_fields(subject, body, BodyFormat::plain, 0); });
    print_result();
    print_error([&] { (void)live.submit_fields(subject, missing_body); });
    print_result();
}
