#include "chat/application/chat_service.hpp"

#include <functional>
#include <stdexcept>
#include <string_view>

namespace chat {

ChatService::ChatService(ChatGateway& gateway)
    : gateway(gateway) {}

void ChatService::sendMessage(
    const std::string& message,
    const std::function<void(std::string_view)>& on_token
) {
    if (message.empty()) {
        throw std::invalid_argument("Message cannot be empty");
    }

    gateway.generate(message, on_token);
}

} // namespace chat
