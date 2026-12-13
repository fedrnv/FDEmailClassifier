/* Copyright 2026 FDEmailClassifier contributors
 * SPDX-License-Identifier: Apache-2.0 */
#include "fdemailclassifier.hpp"

// An embedding host calls this with an exclusively owned session it transferred.
// The return value contains schema-v1 classification JSON.
std::string classify(FdecHandle transferred_session, std::string_view subject,
                     std::string_view body) {
    auto session = fdec::v1::Session::adopt(transferred_session);
    auto request = session.submit_fields(subject, body);
    return request.wait().json();
}
