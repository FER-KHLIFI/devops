#include "access_node.hpp"
#include <cassert>
#include <iostream>

int main() {
    AccessNode n;
    n.setBadge("ACTIVE", true);
    n.setBadge("REVOKED", false);
    n.update(0, false, true);
    auto ok = n.presentBadge("ACTIVE", 0);
    assert(ok.accepted && ok.emitted && n.isUnlocked());
    auto dup = n.presentBadge("ACTIVE", 500);
    assert(!dup.emitted && dup.reason == "DUPLICATE_IGNORED");
    n.update(2999, false, true);
    assert(n.isUnlocked());
    n.update(3000, false, true);
    assert(!n.isUnlocked());
    assert(n.presentBadge("REVOKED", 4000).reason == "BADGE_REVOKED");
    assert(n.presentBadge("UNKNOWN", 5000).reason == "BADGE_UNKNOWN");
    assert(n.presentBadge("bad badge", 6000).reason == "BADGE_MALFORMED");
    n.update(7000, false, false);
    assert(!n.presentBadge("ACTIVE", 7000).accepted);
    assert(!n.isUnlocked());
    n.update(8000, true, true);
    n.update(18000, true, true);
    assert(!n.doorAlert());
    n.update(18001, true, true);
    assert(n.doorAlert());
    n.update(18002, false, true);
    assert(!n.doorAlert());
    std::cout << "OK - 12 checks AccessNode\n";
}
