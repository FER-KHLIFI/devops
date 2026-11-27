#pragma once
#include <string>
struct mosquitto;
class MqttPublisher {
public:
    MqttPublisher();
    ~MqttPublisher();
    MqttPublisher(const MqttPublisher&) = delete;
    MqttPublisher& operator=(const MqttPublisher&) = delete;
    bool publishBadge(const std::string& badgeId, const std::string& decision,
                      bool doorOpen);
    bool connected() const { return connected_; }
private:
    mosquitto* client_ = nullptr;
    bool connected_ = false;
};
