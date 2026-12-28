#pragma once

#include <functional>
#include <string>
#include <string_view>
#include "chat/ports/chat_gateway.hpp"

namespace chat {

class ChatService {
private:
    ChatGateway& gateway;

public:
    explicit ChatService(ChatGateway& gateway);

    void sendMessage(
        const std::string& message,
        const std::function<void(std::string_view)>& on_token
    );
};

} // namespace chat
