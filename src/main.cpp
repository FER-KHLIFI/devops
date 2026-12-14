// AccessNode node simulator: simulated HAL driven from stdin.
// Sensors: RFID reader + door contact. Actuators: door strike + alarm.
#include "access_controller.hpp"
#include "access_node.hpp"
#include "hal.hpp"
#ifdef ACCESSNODE_WITH_MQTT
#include "mqtt_publisher.hpp"
#endif
#include <deque>
#include <iostream>
#include <string>

namespace {
struct SimReader : IBadgeReader {
    std::deque<std::string> queue;
    std::optional<std::string> poll() override {
        if (queue.empty()) return std::nullopt;
        auto id = queue.front(); queue.pop_front(); return id;
    }
};
struct SimDoor : IDoorSensor {
    DoorReading state = DoorReading::Closed;
    DoorReading read() override { return state; }
};
struct SimLock : ILockActuator {
    bool unlocked = false;
    void setUnlocked(bool u) override { unlocked = u; }
};
struct SimAlarm : IAlarmActuator {
    bool active = false;
    void setActive(bool a) override { active = a; }
};
struct SimLink : ILinkMonitor {
    bool up = true;
    bool isUp() override { return up; }
};
}  // namespace

int main() {
    AccessNode node;
    SimReader reader; SimDoor door; SimLock lock; SimAlarm alarm; SimLink link;
#ifdef ACCESSNODE_WITH_MQTT
    MqttPublisher mqtt;
    std::cout << "MQTT: " << (mqtt.connected() ? "connected to " : "not connected to ")
              << mqtt.host() << ":" << mqtt.port() << "\n";
#endif
    AccessController controller(node, reader, door, lock, alarm, link,
        [&](const std::string& id, const Decision& d, bool doorOpen) {
            std::cout << d.reason << " | event=" << (d.emitted ? "yes" : "no") << "\n";
#ifdef ACCESSNODE_WITH_MQTT
            if (d.emitted && link.up) {
                std::cout << "MQTT publish: "
                          << (mqtt.publishBadge(id, d.reason, doorOpen) ? "sent" : "failed") << "\n";
            } else if (d.emitted) {
                std::cout << "MQTT publish: skipped (network simulated off)\n";
            }
#else
            (void)id; (void)doorOpen;
#endif
        });

    node.setBadge("RFID-001", true);
    node.setBadge("RFID-002", true);
    node.setBadge("RFID-003", false);
    long long nowMs = 0;
    controller.tick(nowMs);
    std::cout << "AccessNode - simulateur local (HAL simulee)\n"
              << "Commandes: badge <ID> | time <ms> | door open|closed|error | network on|off | status | quit\n";
    std::string command;
    while (std::cin >> command) {
        if (command == "quit") break;
        if (command == "badge") {
            std::string id; std::cin >> id;
            reader.queue.push_back(id);
        } else if (command == "time") {
            long long advance; std::cin >> advance;
            if (!std::cin || advance < 0) {
                std::cin.clear();
                std::cout << "Time must be >= 0\n";
                continue;
            }
            controller.advance(nowMs, nowMs + advance);
            nowMs += advance;
        } else if (command == "door") {
            std::string val; std::cin >> val;
            if (val == "open") door.state = DoorReading::Open;
            else if (val == "closed") door.state = DoorReading::Closed;
            else if (val == "error") door.state = DoorReading::Error;
            else { std::cout << "Unknown door value\n"; continue; }
        } else if (command == "network") {
            std::string val; std::cin >> val;
            if (val == "on") link.up = true;
            else if (val == "off") link.up = false;
            else { std::cout << "Unknown network value\n"; continue; }
        } else if (command != "status") {
            std::cout << "Unknown command\n";
            continue;
        }
        controller.tick(nowMs);
        std::cout << "t=" << nowMs << "ms, lock=" << (lock.unlocked ? "UNLOCKED" : "LOCKED")
                  << ", door=" << (controller.doorOpen() ? "OPEN" : "CLOSED")
                  << ", alert=" << (alarm.active ? "ON" : "OFF")
                  << ", events=" << node.emittedEvents() << std::endl;
    }
}
