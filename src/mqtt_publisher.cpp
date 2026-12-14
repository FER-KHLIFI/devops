#include "mqtt_publisher.hpp"
#include "event_json.hpp"
#include <mosquitto.h>
#include <chrono>
#include <cstdlib>
#include <random>

namespace {
std::string envOr(const char* name, const char* fallback) {
    const char* v = std::getenv(name);
    return (v && *v) ? std::string(v) : std::string(fallback);
}
void publishCallback(mosquitto*, void* obj, int mid) {
    static_cast<MqttPublisher*>(obj)->onPublished(mid);
}
}

void MqttPublisher::onPublished(int mid) {
    { std::lock_guard<std::mutex> lock(mu_); acked_.insert(mid); }
    cv_.notify_all();
}

MqttPublisher::MqttPublisher()
    : host_(envOr("ACCESSNODE_MQTT_HOST", "127.0.0.1")),
      port_(std::atoi(envOr("ACCESSNODE_MQTT_PORT", "1883").c_str())),
      rng_(std::random_device{}()) {
    mosquitto_lib_init();
    client_ = mosquitto_new(nullptr, true, this);
    if (!client_) return;
    mosquitto_publish_callback_set(client_, publishCallback);
    // Retained Last Will: the broker publishes "offline" if the node dies.
    const char offline[] = "offline";
    mosquitto_will_set(client_, "accessnode/status", sizeof(offline) - 1, offline, 1, true);
    mosquitto_reconnect_delay_set(client_, 1, 10, false);
    if (mosquitto_connect(client_, host_.c_str(), port_, 10) == MOSQ_ERR_SUCCESS) {
        connected_ = true;
        mosquitto_loop_start(client_);
        const char online[] = "online";
        mosquitto_publish(client_, nullptr, "accessnode/status", sizeof(online) - 1, online, 1, true);
    }
}

MqttPublisher::~MqttPublisher() {
    if (client_) {
        if (connected_) {
            const char offline[] = "offline";
            mosquitto_publish(client_, nullptr, "accessnode/status", sizeof(offline) - 1, offline, 1, true);
            mosquitto_disconnect(client_);
            mosquitto_loop_stop(client_, false);
        }
        mosquitto_destroy(client_);
    }
    mosquitto_lib_cleanup();
}

bool MqttPublisher::publishBadge(const std::string& badgeId, const std::string& decision, bool doorOpen) {
    if (!connected_) return false;
    const std::time_t now = std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
    const std::string json = accessnode::buildEventJson(accessnode::uuid4(rng_), badgeId, decision,
                                                        accessnode::formatUtc(now), doorOpen);
    int mid = 0;
    if (mosquitto_publish(client_, &mid, "accessnode/events", static_cast<int>(json.size()),
                          json.data(), 1, false) != MOSQ_ERR_SUCCESS) {
        return false;
    }
    std::unique_lock<std::mutex> lock(mu_);
    const bool acked = cv_.wait_for(lock, std::chrono::seconds(2), [&] { return acked_.count(mid) > 0; });
    acked_.erase(mid);
    return acked;
}
