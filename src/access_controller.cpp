#include "access_controller.hpp"
#include <utility>

AccessController::AccessController(AccessNode& node, IBadgeReader& reader, IDoorSensor& door,
                                   ILockActuator& lock, IAlarmActuator& alarm, ILinkMonitor& link,
                                   EventSink sink)
    : node_(node), reader_(reader), door_(door), lock_(lock), alarm_(alarm), link_(link),
      sink_(std::move(sink)) {
    lock_.setUnlocked(false);  // fail-secure at power-up
    alarm_.setActive(false);
}

void AccessController::advance(long long fromMs, long long toMs) {
    for (long long t = fromMs + kDoorPollMs; t < toMs; t += kDoorPollMs) tick(t);
    tick(toMs);
}

void AccessController::tick(long long nowMs) {
    const DoorReading reading = door_.read();
    if (reading == DoorReading::Error) {
        // Keep the last known state; a read error never opens the door.
        ++doorErrors_;
    } else {
        doorErrors_ = 0;
        doorOpen_ = (reading == DoorReading::Open);
    }

    const bool linkUp = link_.isUp();
    node_.update(nowMs, doorOpen_, linkUp);

    if (auto badge = reader_.poll()) {
        const Decision d = node_.presentBadge(*badge, nowMs);
        if (sink_) sink_(*badge, d, doorOpen_);  // caller publishes only if d.emitted
    }

    lock_.setUnlocked(node_.isUnlocked());
    alarm_.setActive(node_.doorAlert());
}
