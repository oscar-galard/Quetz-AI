#include "chat/presentation/terminal_chat.hpp"

#include <exception>
#include <iostream>
#include <string>

namespace chat {

TerminalChat::TerminalChat(ChatService& service)
    : service(service) {}

void TerminalChat::printWelcome() const {
    constexpr auto green = "\033[1;32m";
    constexpr auto reset = "\033[0m";
    std::cout
        << "\n"
        << green << "==============================\n"
        << "       Q U E T Z - A I\n"
        << "==============================" << reset << "\n"
        << "Type /help for commands.\n"
        << "Type /exit to quit.\n\n";
}

void TerminalChat::printHelp() const {
    std::cout
        << "\nAvailable commands:\n"
        << "  /help   Show this help\n"
        << "  /exit   Exit application\n\n";
}

void TerminalChat::run() {
    printWelcome();

    std::string input;

    while (true) {
        std::cout << "\033[1;32mYou > \033[0m";

        if (!std::getline(std::cin, input)) {
            break;
        }

        if (input == "/exit" || input == "/quit") {
            break;
        }

        if (input == "/help") {
            printHelp();
            continue;
        }

        if (input.empty()) {
            continue;
        }

        try {
            std::cout << std::flush;

            service.sendMessage(input, [](std::string_view chunk) {
                std::cout << chunk << std::flush;
            });

            std::cout << "\n\n";
        } catch (const std::exception& e) {
            std::cerr << "\nError: " << e.what() << "\n\n";
        }
    }

    std::cout << "\nGoodbye!\n";
}

} // namespace chat
