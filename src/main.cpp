#include "access_node.hpp"
#ifdef ACCESSNODE_WITH_MQTT
#include "mqtt_publisher.hpp"
#endif
#include <iostream>
#include <string>

int main() {
    AccessNode node;
#ifdef ACCESSNODE_WITH_MQTT
    MqttPublisher mqtt;
    std::cout << "MQTT: " << (mqtt.connected() ? "connected to localhost:1883" : "not connected") << "\n";
#endif
    node.setBadge("RFID-001", true);
    node.setBadge("RFID-002", true);
    node.setBadge("RFID-003", false);
    long long nowMs = 0;
    bool doorOpen = false;
    bool networkOk = true;
    node.update(nowMs, doorOpen, networkOk);
    std::cout << "AccessNode - simulateur local (sans materiel)\n"
              << "Commandes: badge <ID> | time <ms> | door open|closed | network on|off | status | quit\n";
    std::string command;
    while (std::cin >> command) {
        if (command == "quit") break;
        if (command == "badge") {
            std::string id; std::cin >> id;
            auto d = node.presentBadge(id, nowMs);
            std::cout << d.reason << " | event=" << (d.emitted ? "yes" : "no") << "\n";
#ifdef ACCESSNODE_WITH_MQTT
            if (d.emitted && networkOk) {
                std::cout << "MQTT publish: "
                          << (mqtt.publishBadge(id, d.reason, doorOpen) ? "sent" : "failed") << "\n";
            } else if (d.emitted && !networkOk) {
                std::cout << "MQTT publish: skipped (network simulated off)\n";
            }
#endif
        } else if (command == "time") {
            long long advance; std::cin >> advance;
            if (advance < 0) { std::cout << "Time must be >= 0\n"; continue; }
            nowMs += advance;
        } else if (command == "door") {
            std::string val; std::cin >> val;
            if (val == "open") doorOpen = true;
            else if (val == "closed") doorOpen = false;
            else { std::cout << "Unknown door value\n"; continue; }
        } else if (command == "network") {
            std::string val; std::cin >> val;
            if (val == "on") networkOk = true;
            else if (val == "off") networkOk = false;
            else { std::cout << "Unknown network value\n"; continue; }
        } else if (command != "status") {
            std::cout << "Unknown command\n";
            continue;
        }
        node.update(nowMs, doorOpen, networkOk);
        std::cout << "t=" << nowMs << "ms, lock=" << (node.isUnlocked()?"UNLOCKED":"LOCKED")
                  << ", door=" << (doorOpen?"OPEN":"CLOSED")
                  << ", alert=" << (node.doorAlert()?"ON":"OFF")
                  << ", events=" << node.emittedEvents() << "\n";
    }
}
