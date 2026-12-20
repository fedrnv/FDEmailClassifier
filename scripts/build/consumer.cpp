// SPDX-License-Identifier: Apache-2.0
#include "fdemailclassifier.hpp"

int main() {
    auto session = fdec::v1::Session::adopt(0);
    return static_cast<int>(fdec_v1_abi_version());
}
