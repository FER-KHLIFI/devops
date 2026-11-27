#include "access_node.hpp"
#include <cctype>

void AccessNode::setBadge(const std::string& id, bool active) { badges_[id] = active; }

Decision AccessNode::presentBadge(const std::string& id, long long nowMs) {
    // A badge must be a non-empty identifier of 1 to 64 safe characters.
    bool valid = !id.empty() && id.size() <= 64;
    for (unsigned char c : id) {
        if (!(std::isalnum(c) || c == '-' || c == '_')) valid = false;
    }
    if (!valid) { ++emitted_; return {false, true, "BADGE_MALFORMED"}; }
    auto seen = lastSeen_.find(id);
    if (seen != lastSeen_.end() && nowMs >= seen->second && nowMs - seen->second < 1000) {
        return {false, false, "DUPLICATE_IGNORED"};
    }
    lastSeen_[id] = nowMs;
    ++emitted_;
    auto it = badges_.find(id);
    if (it == badges_.end()) return {false, true, "BADGE_UNKNOWN"};
    if (!it->second) return {false, true, "BADGE_REVOKED"};
    if (!networkOk_) return {false, true, "NETWORK_UNAVAILABLE"};
    unlocked_ = true;
    unlockUntilMs_ = nowMs + 3000;
    doorOpenFromMs_ = -1;
    alert_ = false;
    return {true, true, "ACCESS_GRANTED"};
}

void AccessNode::update(long long nowMs, bool doorOpen, bool networkOk) {
    networkOk_ = networkOk;
    if (!networkOk_ || nowMs >= unlockUntilMs_) unlocked_ = false;
    if (doorOpen) {
        if (doorOpenFromMs_ < 0) doorOpenFromMs_ = nowMs;
        // Prototype assumption: alert after the door has been continuously open >10 s.
        if (nowMs - doorOpenFromMs_ > 10000) alert_ = true;
    } else {
        doorOpenFromMs_ = -1;
        alert_ = false;
    }
}

bool AccessNode::isUnlocked() const { return unlocked_; }
bool AccessNode::doorAlert() const { return alert_; }
unsigned long AccessNode::emittedEvents() const { return emitted_; }
