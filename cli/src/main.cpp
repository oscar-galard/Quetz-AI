#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>

#include <curl/curl.h>

#include "chat/infrastructure/curl_chat_gateway.hpp"
#include "chat/application/chat_service.hpp"
#include "chat/presentation/terminal_chat.hpp"

class CurlGlobal {
public:
    CurlGlobal() {
        const CURLcode result = curl_global_init(CURL_GLOBAL_DEFAULT);

        if (result != CURLE_OK) {
            throw std::runtime_error("Failed to initialize libcurl");
        }
    }

    ~CurlGlobal() {
        curl_global_cleanup();
    }

    CurlGlobal(const CurlGlobal&) = delete;
    CurlGlobal& operator=(const CurlGlobal&) = delete;
};

int main() {
    try {
        CurlGlobal curl_runtime;

        const char* env_url = std::getenv("CHAT_API_URL");
        const std::string base_url = env_url ? env_url : "http://localhost:8000";

        chat::CurlChatGateway gateway(base_url);
        chat::ChatService service(gateway);
        chat::TerminalChat terminal(service);

        terminal.run();
    } catch (const std::exception& e) {
        std::cerr << "Fatal error: " << e.what() << "\n";
        return 1;
    }

    return 0;
}
