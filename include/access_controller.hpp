#pragma once
#include "access_node.hpp"
#include "hal.hpp"
#include <functional>
#include <string>

// Glue between the HAL and the pure decision logic of AccessNode.
// One call to tick() = one control-loop iteration (every 100-200 ms on target).
class AccessController {
public:
    using EventSink = std::function<void(const std::string& badgeId,
                                         const Decision& decision,
                                         bool doorOpen)>;

    AccessController(AccessNode& node, IBadgeReader& reader, IDoorSensor& door,
                     ILockActuator& lock, IAlarmActuator& alarm, ILinkMonitor& link,
                     EventSink sink);

    void tick(long long nowMs);

    bool doorOpen() const { return doorOpen_; }
    unsigned doorSensorErrors() const { return doorErrors_; }

private:
    AccessNode& node_;
    IBadgeReader& reader_;
    IDoorSensor& door_;
    ILockActuator& lock_;
    IAlarmActuator& alarm_;
    ILinkMonitor& link_;
    EventSink sink_;
    bool doorOpen_ = false;
    unsigned doorErrors_ = 0;
};
