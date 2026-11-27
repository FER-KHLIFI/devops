#pragma once
#include <string>
#include <unordered_map>

struct Decision {
    bool accepted;
    bool emitted;
    std::string reason;
};

class AccessNode {
public:
    void setBadge(const std::string& id, bool active);
    Decision presentBadge(const std::string& id, long long nowMs);
    void update(long long nowMs, bool doorOpen, bool networkOk);
    bool isUnlocked() const;
    bool doorAlert() const;
    unsigned long emittedEvents() const;
private:
    std::unordered_map<std::string,bool> badges_;
    std::unordered_map<std::string,long long> lastSeen_;
    long long unlockUntilMs_ = 0;
    long long doorOpenFromMs_ = -1;
    bool unlocked_ = false;
    bool alert_ = false;
    bool networkOk_ = true;
    unsigned long emitted_ = 0;
};
