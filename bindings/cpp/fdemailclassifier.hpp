/* Copyright 2026 FDEmailClassifier contributors
 * SPDX-License-Identifier: Apache-2.0 */
#ifndef FDEMAILCLASSIFIER_CPP_V1_HPP
#define FDEMAILCLASSIFIER_CPP_V1_HPP

#include "fdemailclassifier.h"

#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>

namespace fdec::v1 {

class Error final : public std::runtime_error {
public:
    explicit Error(FdecStatus status)
        : std::runtime_error(fdec_v1_status_message(status)), status_(status) {}

    [[nodiscard]] FdecStatus status() const noexcept { return status_; }

private:
    FdecStatus status_;
};

namespace detail {

inline void check(FdecStatus status) {
    if (status != FDEC_OK) {
        throw Error(status);
    }
}

class Handle {
public:
    explicit Handle(FdecHandle value) noexcept : value_(value) {}
    Handle(const Handle&) = delete;
    Handle& operator=(const Handle&) = delete;
    Handle(Handle&& other) noexcept : value_(other.release()) {}

    Handle& operator=(Handle&& other) noexcept {
        if (this != &other) {
            close();
            value_ = other.release();
        }
        return *this;
    }

    ~Handle() noexcept { close(); }

    [[nodiscard]] FdecHandle get() const noexcept { return value_; }
    [[nodiscard]] FdecHandle release() noexcept { return std::exchange(value_, 0); }

private:
    void close() noexcept {
        if (value_ != 0) {
            (void)fdec_v1_handle_free(value_);
        }
    }

    FdecHandle value_;
};

inline const uint8_t* bytes(std::string_view input) noexcept {
    return reinterpret_cast<const uint8_t*>(input.data());
}

} // namespace detail

enum class BodyFormat : uint32_t { plain = 0, html = 1 };

class Result {
public:
    [[nodiscard]] std::string json() const {
        size_t size = 0;
        detail::check(fdec_v1_result_size(handle_.get(), &size));
        std::string output(size, '\0');
        size_t written = 0;
        detail::check(fdec_v1_result_copy_json(
            handle_.get(), reinterpret_cast<uint8_t*>(output.data()), output.size(), &written));
        output.resize(written);
        return output;
    }

    [[nodiscard]] FdecHandle native_handle() const noexcept { return handle_.get(); }
    [[nodiscard]] FdecHandle release() noexcept { return handle_.release(); }

private:
    friend class Request;
    explicit Result(FdecHandle handle) noexcept : handle_(handle) {}
    detail::Handle handle_;
};

class Request {
public:
    void cancel() const { detail::check(fdec_v1_request_cancel(handle_.get())); }

    [[nodiscard]] Result wait() const {
        FdecHandle result = 0;
        detail::check(fdec_v1_request_wait(handle_.get(), &result));
        return Result(result);
    }

    [[nodiscard]] FdecHandle native_handle() const noexcept { return handle_.get(); }
    [[nodiscard]] FdecHandle release() noexcept { return handle_.release(); }

private:
    friend class Session;
    explicit Request(FdecHandle handle) noexcept : handle_(handle) {}
    detail::Handle handle_;
};

class Session {
public:
    // On success the caller transfers exclusive ownership of the live session.
    [[nodiscard]] static Session adopt(FdecHandle transferred_session) {
        if (fdec_v1_abi_version() != 1) {
            throw std::runtime_error("incompatible FDEmailClassifier C ABI version");
        }
        if (transferred_session == 0) {
            throw Error(FDEC_INVALID_HANDLE);
        }
        return Session(transferred_session);
    }

    [[nodiscard]] Request submit_fields(std::string_view subject, std::string_view body,
                                        BodyFormat format = BodyFormat::plain,
                                        uint32_t attempts = 1) const {
        FdecHandle request = 0;
        detail::check(fdec_v1_submit_fields(
            handle_.get(), detail::bytes(subject), subject.size(), detail::bytes(body), body.size(),
            static_cast<uint32_t>(format), attempts, &request));
        return Request(request);
    }

    [[nodiscard]] Request submit_mime(std::string_view mime, uint32_t attempts = 1) const {
        FdecHandle request = 0;
        detail::check(fdec_v1_submit_mime(
            handle_.get(), detail::bytes(mime), mime.size(), attempts, &request));
        return Request(request);
    }

    [[nodiscard]] FdecHandle native_handle() const noexcept { return handle_.get(); }
    [[nodiscard]] FdecHandle release() noexcept { return handle_.release(); }

private:
    explicit Session(FdecHandle handle) noexcept : handle_(handle) {}
    detail::Handle handle_;
};

} // namespace fdec::v1

#endif
