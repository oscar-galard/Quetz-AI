#include <cassert>
#include <functional>
#include <iostream>
#include <stdexcept>
#include <string>
#include <string_view>

#include "chat/application/chat_service.hpp"

class MockChatGateway final : public chat::ChatGateway {
public:
    void generate(
        const std::string& message,
        const std::function<void(std::string_view)>& on_token
    ) override {
        on_token("Mock response to: " + message);
    }
};

int main() {
    MockChatGateway gateway;
    chat::ChatService service(gateway);

    std::string reply;
    service.sendMessage("Hello!", [&](std::string_view chunk) {
        reply.append(chunk);
    });
    assert(reply == "Mock response to: Hello!");

    bool rejected_empty = false;
    try {
        service.sendMessage("", [](std::string_view) {});
    } catch (const std::invalid_argument&) {
        rejected_empty = true;
    }
    assert(rejected_empty);

    std::cout << "ChatService tests passed\n";
}
