#pragma once
// Hardware Abstraction Layer (REQ-C01 / C-01).
// The business logic (AccessNode, AccessController) only sees these interfaces.
// The PC build uses simulated implementations; a real target (ESP32, Raspberry Pi)
// would provide drivers for an RFID reader, a reed switch and a door strike.
#include <optional>
#include <string>

enum class DoorReading { Closed, Open, Error };

// Sensor 1: RFID badge reader. Returns a badge id when a badge is presented.
class IBadgeReader {
public:
    virtual ~IBadgeReader() = default;
    virtual std::optional<std::string> poll() = 0;
};

// Sensor 2: door contact (open / closed / read error).
class IDoorSensor {
public:
    virtual ~IDoorSensor() = default;
    virtual DoorReading read() = 0;
};

// Actuator 1: electric door strike. Safe position = locked.
class ILockActuator {
public:
    virtual ~ILockActuator() = default;
    virtual void setUnlocked(bool unlocked) = 0;
};

// Actuator 2: local alarm (buzzer / LED) for a door held open.
class IAlarmActuator {
public:
    virtual ~IAlarmActuator() = default;
    virtual void setActive(bool active) = 0;
};

// Network link status (MQTT connectivity) as seen by the node.
class ILinkMonitor {
public:
    virtual ~ILinkMonitor() = default;
    virtual bool isUp() = 0;
};
