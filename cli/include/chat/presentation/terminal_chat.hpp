#pragma once

#include "chat/application/chat_service.hpp"

namespace chat {

class TerminalChat {
private:
    ChatService& service;

    void printWelcome() const;
    void printHelp() const;

public:
    explicit TerminalChat(ChatService& service);

    void run();
};

} // namespace chat
