#include "chat/infrastructure/curl_chat_gateway.hpp"

#include <array>
#include <filesystem>
#include <functional>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>

#include <nlohmann/json.hpp>

namespace chat {

using json = nlohmann::json;

struct CurlSlistDeleter {
    void operator()(curl_slist* headers) const {
        curl_slist_free_all(headers);
    }
};

using CurlHeaders = std::unique_ptr<curl_slist, CurlSlistDeleter>;

CurlChatGateway::CurlChatGateway(const std::string& url)
    : curl(curl_easy_init()),
      base_url(url) {

    if (!curl) {
        throw std::runtime_error("Failed to initialize CURL");
    }

    curl_easy_setopt(curl, CURLOPT_USERAGENT, "chat-cli/1.0");
    curl_easy_setopt(curl, CURLOPT_FOLLOWLOCATION, 1L);
    curl_easy_setopt(curl, CURLOPT_CONNECTTIMEOUT, 5L);
    // Streams send data continuously, so a stall is a better failure signal
    // than a fixed total-time cap.
    curl_easy_setopt(curl, CURLOPT_LOW_SPEED_LIMIT, 1L);
    curl_easy_setopt(curl, CURLOPT_LOW_SPEED_TIME, 60L);
    curl_easy_setopt(curl, CURLOPT_NOSIGNAL, 1L);
    curl_easy_setopt(curl, CURLOPT_ERRORBUFFER, error_buffer.data());
}

CurlChatGateway::~CurlChatGateway() {
    if (curl) {
        curl_easy_cleanup(curl);
    }
}

size_t CurlChatGateway::writeCallback(
    void* contents,
    size_t size,
    size_t nmemb,
    void* userdata
) {
    const size_t total_size = size * nmemb;
    auto* on_token = static_cast<std::function<void(std::string_view)>*>(userdata);

    try {
        (*on_token)(
            std::string_view(static_cast<const char*>(contents), total_size)
        );
    } catch (...) {
        // Do not allow C++ exceptions to cross the libcurl C callback boundary.
        // Returning 0 makes libcurl fail with CURLE_WRITE_ERROR.
        return 0;
    }

    return total_size;
}

void CurlChatGateway::generate(
    const std::string& message,
    const std::function<void(std::string_view)>& on_token
) {
    // The API resolves all project paths against the caller's working
    // directory, so the harness knows where to create files (like a pwd).
    std::error_code cwd_error;
    const std::filesystem::path cwd = std::filesystem::current_path(cwd_error);
    json payload = {{"message", message}};
    if (!cwd_error) {
        payload["cwd"] = cwd.string();
    }
    const std::string request_body = payload.dump();
    const std::string endpoint = base_url + "/api/generate";

    error_buffer.fill('\0');

    curl_slist* raw_headers = curl_slist_append(nullptr, "Content-Type: application/json");
    if (!raw_headers) {
        throw std::runtime_error("Failed to allocate HTTP headers");
    }

    curl_slist* with_accept = curl_slist_append(raw_headers, "Accept: text/plain");
    if (!with_accept) {
        curl_slist_free_all(raw_headers);
        throw std::runtime_error("Failed to append HTTP header");
    }

    // unique_ptr::reset() deletes the old pointer, so wrap the list only once.
    const CurlHeaders headers(with_accept);

    curl_easy_setopt(curl, CURLOPT_URL, endpoint.c_str());
    curl_easy_setopt(curl, CURLOPT_POST, 1L);
    curl_easy_setopt(curl, CURLOPT_POSTFIELDS, request_body.c_str());
    curl_easy_setopt(curl, CURLOPT_POSTFIELDSIZE, static_cast<long>(request_body.size()));
    curl_easy_setopt(curl, CURLOPT_HTTPHEADER, headers.get());
    curl_easy_setopt(curl, CURLOPT_WRITEFUNCTION, writeCallback);
    curl_easy_setopt(curl, CURLOPT_WRITEDATA, const_cast<std::function<void(std::string_view)>*>(&on_token));

    const CURLcode result = curl_easy_perform(curl);
    if (result != CURLE_OK) {
        const std::string error = error_buffer[0] != '\0'
            ? error_buffer.data()
            : curl_easy_strerror(result);

        throw std::runtime_error("CURL error: " + error);
    }

    long response_code = 0;
    curl_easy_getinfo(curl, CURLINFO_RESPONSE_CODE, &response_code);

    if (response_code < 200 || response_code >= 300) {
        throw std::runtime_error("HTTP error " + std::to_string(response_code));
    }
}

} // namespace chat
