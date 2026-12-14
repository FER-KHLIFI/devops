#pragma once
#include <condition_variable>
#include <mutex>
#include <random>
#include <set>
#include <string>
struct mosquitto;
// MQTT adapter (network side of the HAL). Broker address from
// ACCESSNODE_MQTT_HOST / ACCESSNODE_MQTT_PORT (default 127.0.0.1:1883).
class MqttPublisher {
public:
    MqttPublisher();
    ~MqttPublisher();
    MqttPublisher(const MqttPublisher&) = delete;
    MqttPublisher& operator=(const MqttPublisher&) = delete;
    // Returns true only once the broker has acknowledged the message (QoS 1 PUBACK).
    bool publishBadge(const std::string& badgeId, const std::string& decision,
                      bool doorOpen);
    void onPublished(int mid);
    bool connected() const { return connected_; }
    const std::string& host() const { return host_; }
    int port() const { return port_; }
private:
    std::string host_;
    int port_;
    std::mt19937_64 rng_;
    mosquitto* client_ = nullptr;
    bool connected_ = false;
    std::mutex mu_;
    std::condition_variable cv_;
    std::set<int> acked_;
};
