#include "mqtt_publisher.hpp"
#include <mosquitto.h>
#include <chrono>
#include <ctime>
#include <iomanip>
#include <random>
#include <sstream>

namespace {
std::string escapeJson(const std::string& s) {
    std::ostringstream out;
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out << '\\' << static_cast<char>(c); }
        else if (c < 0x20) { out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << static_cast<unsigned>(c) << std::dec; }
        else { out << static_cast<char>(c); }
    }
    return out.str();
}
std::string timestampUtc() {
    auto now = std::chrono::system_clock::now();
    std::time_t t = std::chrono::system_clock::to_time_t(now);
    std::tm utc{};
    gmtime_r(&t, &utc);
    std::ostringstream out;
    out << std::put_time(&utc, "%Y-%m-%dT%H:%M:%SZ");
    return out.str();
}
std::string uuid4() {
    std::random_device rd;
    std::mt19937_64 rng(rd());
    std::uniform_int_distribution<unsigned> hex(0,15);
    std::string s = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx";
    for (auto& c : s) {
        if (c == 'x') c = "0123456789abcdef"[hex(rng)];
        else if (c == 'y') c = "89ab"[hex(rng) % 4];
    }
    return s;
}
}
MqttPublisher::MqttPublisher() {
    mosquitto_lib_init();
    client_ = mosquitto_new(nullptr, true, nullptr);
    if (client_ && mosquitto_connect(client_, "127.0.0.1", 1883, 30) == MOSQ_ERR_SUCCESS) {
        connected_ = true;
        mosquitto_loop_start(client_);
    }
}
MqttPublisher::~MqttPublisher() {
    if (client_) {
        if (connected_) { mosquitto_loop_stop(client_, true); mosquitto_disconnect(client_); }
        mosquitto_destroy(client_);
    }
    mosquitto_lib_cleanup();
}
bool MqttPublisher::publishBadge(const std::string& badgeId, const std::string& decision, bool doorOpen) {
    if (!connected_) return false;
    std::string json = "{\"version\":1,\"event_id\":\"" + uuid4()
        + "\",\"badge_id\":\"" + escapeJson(badgeId)
        + "\",\"timestamp\":\"" + timestampUtc()
        + "\",\"door_state\":\"" + (doorOpen ? "open" : "closed")
        + "\",\"decision\":\"" + escapeJson(decision) + "\"}";
    return mosquitto_publish(client_, nullptr, "accessnode/events", static_cast<int>(json.size()), json.data(), 1, false) == MOSQ_ERR_SUCCESS;
}
