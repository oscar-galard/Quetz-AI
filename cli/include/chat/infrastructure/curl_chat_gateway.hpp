#pragma once

#include <array>
#include <functional>
#include <string>
#include <string_view>
#include <curl/curl.h>

#include "chat/ports/chat_gateway.hpp"

namespace chat {

class CurlChatGateway final : public ChatGateway {
private:
    CURL* curl;
    std::string base_url;
    // libcurl keeps this pointer in the handle, so it must outlive generate().
    std::array<char, CURL_ERROR_SIZE> error_buffer{};

    static size_t writeCallback(
        void* contents,
        size_t size,
        size_t nmemb,
        void* userdata
    );

public:
    explicit CurlChatGateway(const std::string& base_url);

    ~CurlChatGateway() override;

    CurlChatGateway(const CurlChatGateway&) = delete;
    CurlChatGateway& operator=(const CurlChatGateway&) = delete;

    void generate(
        const std::string& message,
        const std::function<void(std::string_view)>& on_token
    ) override;
};

} // namespace chat
