#pragma once

#include <functional>
#include <string>
#include <string_view>

namespace chat {

class ChatGateway {
public:
    virtual ~ChatGateway() = default;

    virtual void generate(
        const std::string& message,
        const std::function<void(std::string_view)>& on_token
    ) = 0;
};

} // namespace chat
