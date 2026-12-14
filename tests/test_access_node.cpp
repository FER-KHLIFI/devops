// Unit tests of the AccessNode node (C++17, no external framework).
// Each case is registered as its own CTest test (see CMakeLists.txt) so the
// JUnit report contains one <testcase> per requirement-linked test.
// Usage: accessnode_tests <case>   |   accessnode_tests all
#include "access_controller.hpp"
#include "access_node.hpp"
#include "event_json.hpp"
#include "hal.hpp"

#include <algorithm>
#include <chrono>
#include <deque>
#include <functional>
#include <iostream>
#include <map>
#include <regex>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
int g_checks = 0;
#define CHECK(cond) do { ++g_checks; if (!(cond)) throw std::runtime_error( \
    std::string(__FILE__) + ":" + std::to_string(__LINE__) + " CHECK(" #cond ") failed"); } while (0)

AccessNode makeNode() {
    AccessNode n;
    n.setBadge("ACTIVE", true);
    n.setBadge("REVOKED", false);
    n.update(0, false, true);
    return n;
}

// --- Fake HAL (test doubles) -------------------------------------------------
struct FakeReader : IBadgeReader {
    std::deque<std::string> q;
    std::optional<std::string> poll() override {
        if (q.empty()) return std::nullopt;
        auto v = q.front(); q.pop_front(); return v;
    }
};
struct FakeDoor : IDoorSensor { DoorReading v = DoorReading::Closed; DoorReading read() override { return v; } };
struct FakeLock : ILockActuator { bool unlocked = true; int writes = 0; void setUnlocked(bool u) override { unlocked = u; ++writes; } };
struct FakeAlarm : IAlarmActuator { bool active = true; void setActive(bool a) override { active = a; } };
struct FakeLink : ILinkMonitor { bool up = true; bool isUp() override { return up; } };

// --- Test cases --------------------------------------------------------------
// REQ-F02: active badge in the list -> access granted, door strike released.
void un01() {
    auto n = makeNode();
    auto d = n.presentBadge("ACTIVE", 0);
    CHECK(d.accepted); CHECK(d.emitted); CHECK(d.reason == "ACCESS_GRANTED"); CHECK(n.isUnlocked());
}
// REQ-F03: unknown badge refused, strike stays locked.
void un02() {
    auto n = makeNode();
    auto d = n.presentBadge("UNKNOWN", 0);
    CHECK(!d.accepted); CHECK(d.emitted); CHECK(d.reason == "BADGE_UNKNOWN"); CHECK(!n.isUnlocked());
}
// REQ-F02/F03: revoked badge refused.
void un03() {
    auto n = makeNode();
    auto d = n.presentBadge("REVOKED", 0);
    CHECK(!d.accepted); CHECK(d.reason == "BADGE_REVOKED"); CHECK(!n.isUnlocked());
}
// REQ-F03: malformed identifiers (equivalence classes + length boundaries 0/64/65).
void un04() {
    auto n = makeNode();
    for (const std::string& bad : {std::string(""), std::string("bad badge"), std::string("x;DROP"),
                                  std::string("é"), std::string(65, 'A')}) {
        auto d = n.presentBadge(bad, 0);
        CHECK(!d.accepted); CHECK(d.reason == "BADGE_INVALID"); CHECK(!n.isUnlocked());
    }
    // 64 characters is the upper valid boundary (unknown, but well-formed).
    CHECK(n.presentBadge(std::string(64, 'A'), 0).reason == "BADGE_UNKNOWN");
}
// REQ-F04: unlock lasts 3.0 s (boundaries 2999 / 3000 ms; tolerance +-0.2 s).
void un05() {
    auto n = makeNode();
    CHECK(n.presentBadge("ACTIVE", 10000).accepted);
    n.update(12800, false, true); CHECK(n.isUnlocked());   // 2.8 s
    n.update(12999, false, true); CHECK(n.isUnlocked());   // 2.999 s
    n.update(13000, false, true); CHECK(!n.isUnlocked());  // 3.0 s -> relocked
    n.update(13200, false, true); CHECK(!n.isUnlocked());  // 3.2 s
}
// REQ-F01: identical reads within 1 s are ignored (999 ms vs 1000 ms).
void un06() {
    auto n = makeNode();
    CHECK(n.presentBadge("UNKNOWN", 0).emitted);
    auto dup = n.presentBadge("UNKNOWN", 999);
    CHECK(!dup.emitted); CHECK(dup.reason == "DUPLICATE_IGNORED");
    CHECK(n.presentBadge("UNKNOWN", 1999).emitted);         // 1000 ms after the previous accepted read
    CHECK(n.emittedEvents() == 2);
}
// REQ-F06: alarm strictly after 10 s open (9.9 / 10.0 / 10.1 s), cleared on close.
void un07() {
    auto n = makeNode();
    n.update(1000, true, true);
    n.update(10900, true, true); CHECK(!n.doorAlert());
    n.update(11000, true, true); CHECK(!n.doorAlert());
    n.update(11100, true, true); CHECK(n.doorAlert());
    n.update(11200, false, true); CHECK(!n.doorAlert());
    n.update(11300, true, true); CHECK(!n.doorAlert());     // timer restarts on reopen
}
// REQ-S01: link lost -> logical lock kept, valid badge refused, immediate relock.
void un08() {
    auto n = makeNode();
    CHECK(n.presentBadge("ACTIVE", 0).accepted);
    n.update(500, false, false);
    CHECK(!n.isUnlocked());
    auto d = n.presentBadge("ACTIVE", 2000);
    CHECK(!d.accepted); CHECK(d.reason == "NETWORK_UNAVAILABLE"); CHECK(!n.isUnlocked());
    n.update(3000, false, true);
    CHECK(n.presentBadge("ACTIVE", 4000).accepted);         // recovery
}
// REQ-F07 (node side): one event per accepted read over 100 attempts.
void un09() {
    auto n = makeNode();
    for (int i = 0; i < 100; ++i) CHECK(n.presentBadge("UNKNOWN", i * 1000LL).emitted);
    CHECK(n.emittedEvents() == 100);
}
// REQ-I01: JSON v1 frame with the expected fields and values.
void un10() {
    const auto j = accessnode::buildEventJson("550e8400-e29b-41d4-a716-446655440001", "RFID-001",
                                              "ACCESS_GRANTED", "2026-11-27T12:30:00Z", false);
    CHECK(j == "{\"version\":1,\"event_id\":\"550e8400-e29b-41d4-a716-446655440001\","
               "\"badge_id\":\"RFID-001\",\"timestamp\":\"2026-11-27T12:30:00Z\","
               "\"door_state\":\"closed\",\"decision\":\"ACCESS_GRANTED\"}");
    const auto o = accessnode::buildEventJson("id", "bad badge", "BADGE_INVALID", "t", true);
    CHECK(o.find("\"badge_id\":\"INVALID\"") != std::string::npos);   // raw invalid read never published
    CHECK(o.find("\"door_state\":\"open\"") != std::string::npos);
}
// REQ-I01: UUID v4 format, uniqueness, UTC ISO 8601 timestamp.
void un11() {
    std::mt19937_64 rng(42);
    const std::regex re("^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$");
    std::vector<std::string> ids;
    for (int i = 0; i < 1000; ++i) { ids.push_back(accessnode::uuid4(rng)); CHECK(std::regex_match(ids.back(), re)); }
    std::sort(ids.begin(), ids.end());
    CHECK(std::adjacent_find(ids.begin(), ids.end()) == ids.end());
    CHECK(accessnode::formatUtc(0) == "1970-01-01T00:00:00Z");
    CHECK(accessnode::formatUtc(1796132214) == "2026-12-01T13:36:54Z");
}
// REQ-I01 robustness: JSON escaping of quotes, backslashes and control chars.
void un12() {
    CHECK(accessnode::escapeJson("a\"b\\c") == "a\\\"b\\\\c");
    CHECK(accessnode::escapeJson(std::string("x\ny\x01", 4)) == "x\\u000ay\\u0001");
}
// REQ-C01 + REQ-F02/F04/F06: controller drives actuators through the HAL only.
void un13() {
    auto n = makeNode();
    FakeReader r; FakeDoor door; FakeLock lock; FakeAlarm alarm; FakeLink link;
    std::vector<std::string> events;
    AccessController c(n, r, door, lock, alarm, link,
        [&](const std::string& id, const Decision& d, bool) { if (d.emitted) events.push_back(id + ":" + d.reason); });
    CHECK(!lock.unlocked); CHECK(!alarm.active);             // fail-secure at power-up
    r.q.push_back("ACTIVE"); c.tick(0);
    CHECK(lock.unlocked);
    door.v = DoorReading::Open; c.tick(3000);
    CHECK(!lock.unlocked); CHECK(c.doorOpen());
    c.tick(13001); CHECK(alarm.active);
    door.v = DoorReading::Closed; c.tick(13100); CHECK(!alarm.active);
    r.q.push_back("UNKNOWN"); c.tick(14000);
    CHECK(!lock.unlocked);
    link.up = false; r.q.push_back("ACTIVE"); c.tick(20000);
    CHECK(!lock.unlocked);
    CHECK(events == (std::vector<std::string>{"ACTIVE:ACCESS_GRANTED", "UNKNOWN:BADGE_UNKNOWN",
                                              "ACTIVE:NETWORK_UNAVAILABLE"}));
}
// Robustness: door sensor read errors never unlock and keep the last known state.
void un14() {
    auto n = makeNode();
    FakeReader r; FakeDoor door; FakeLock lock; FakeAlarm alarm; FakeLink link;
    AccessController c(n, r, door, lock, alarm, link, nullptr);
    door.v = DoorReading::Error;
    for (int i = 1; i <= 3; ++i) { c.tick(i * 100); CHECK(!lock.unlocked); }
    CHECK(c.doorSensorErrors() == 3); CHECK(!c.doorOpen());
    // cppcheck-suppress redundantAssignment ; false positive: tick() reads door.v through the IDoorSensor reference
    door.v = DoorReading::Closed; c.tick(1000);
    CHECK(c.doorSensorErrors() == 0);
}
// Historical scenario kept from the first version of the test file (12 checks).
void un15() {
    AccessNode n;
    n.setBadge("ACTIVE", true);
    n.setBadge("REVOKED", false);
    n.update(0, false, true);
    auto ok = n.presentBadge("ACTIVE", 0);
    CHECK(ok.accepted && ok.emitted && n.isUnlocked());
    auto dup = n.presentBadge("ACTIVE", 500);
    CHECK(!dup.emitted && dup.reason == "DUPLICATE_IGNORED");
    n.update(2999, false, true); CHECK(n.isUnlocked());
    n.update(3000, false, true); CHECK(!n.isUnlocked());
    CHECK(n.presentBadge("REVOKED", 4000).reason == "BADGE_REVOKED");
    CHECK(n.presentBadge("UNKNOWN", 5000).reason == "BADGE_UNKNOWN");
    CHECK(n.presentBadge("bad badge", 6000).reason == "BADGE_INVALID");
    n.update(7000, false, false);
    CHECK(!n.presentBadge("ACTIVE", 7000).accepted);
    CHECK(!n.isUnlocked());
    n.update(8000, true, true);
    n.update(18000, true, true); CHECK(!n.doorAlert());
    n.update(18001, true, true); CHECK(n.doorAlert());
    n.update(18002, false, true); CHECK(!n.doorAlert());
}
// REQ-N01 (node part): decision latency p95 < 500 ms over 1000 attempts.
void un16() {
    AccessNode n;
    for (int i = 0; i < 500; ++i) n.setBadge("B" + std::to_string(i), i % 2 == 0);
    std::vector<double> us;
    for (int i = 0; i < 1000; ++i) {
        const std::string id = "B" + std::to_string(i % 600);
        auto t0 = std::chrono::steady_clock::now();
        n.presentBadge(id, i * 2000LL);
        auto t1 = std::chrono::steady_clock::now();
        us.push_back(std::chrono::duration<double, std::micro>(t1 - t0).count());
    }
    std::sort(us.begin(), us.end());
    const double p50 = us[499], p95 = us[949], p99 = us[989];
    std::cout << "decision latency (us): p50=" << p50 << " p95=" << p95 << " p99=" << p99
              << " max=" << us.back() << "\n";
    CHECK(p95 < 500000.0);
}

// REQ-F05: advancing the simulated clock never leaves more than 200 ms between readings.
void un17() {
    struct CountingDoor : IDoorSensor {
        int reads = 0;
        DoorReading read() override { ++reads; return DoorReading::Closed; }
    } door;
    struct Reader : IBadgeReader { std::optional<std::string> poll() override { return std::nullopt; } } reader;
    struct Lock : ILockActuator { void setUnlocked(bool) override {} } lock;
    struct Alarm : IAlarmActuator { void setActive(bool) override {} } alarm;
    struct Link : ILinkMonitor { bool isUp() override { return true; } } link;
    AccessNode node;
    AccessController controller(node, reader, door, lock, alarm, link, nullptr);
    static_assert(AccessController::kDoorPollMs <= 200, "REQ-F05");
    controller.advance(0, 1000);
    CHECK(door.reads == 5);
    door.reads = 0;
    controller.advance(1000, 1201);
    CHECK(door.reads == 2);
}

const std::map<std::string, std::function<void()>>& cases() {
    static const std::map<std::string, std::function<void()>> m = {
        {"UN-01_badge_actif_accorde", un01},
        {"UN-02_badge_inconnu_refuse", un02},
        {"UN-03_badge_revoque_refuse", un03},
        {"UN-04_badge_invalide_refuse", un04},
        {"UN-05_deverrouillage_3s_limites", un05},
        {"UN-06_anti_rebond_1s", un06},
        {"UN-07_alarme_porte_10s_limites", un07},
        {"UN-08_reseau_indisponible_fail_secure", un08},
        {"UN-09_un_evenement_par_tentative", un09},
        {"UN-10_serialisation_json_v1", un10},
        {"UN-11_uuid_v4_et_horodatage_utc", un11},
        {"UN-12_echappement_json", un12},
        {"UN-13_controleur_hal_actionneurs", un13},
        {"UN-14_controleur_erreur_capteur_porte", un14},
        {"UN-15_scenario_historique_12_checks", un15},
        {"UN-16_performance_decision_p95", un16},
        {"UN-17_periode_lecture_porte_200ms", un17},
    };
    return m;
}
}  // namespace

int main(int argc, char** argv) {
    const std::string which = argc > 1 ? argv[1] : "all";
    int failed = 0, run = 0;
    for (const auto& [name, fn] : cases()) {
        if (which != "all" && which != name) continue;
        ++run;
        try { fn(); std::cout << "PASS " << name << "\n"; }
        catch (const std::exception& e) { ++failed; std::cout << "FAIL " << name << ": " << e.what() << "\n"; }
    }
    if (run == 0) { std::cerr << "unknown test case: " << which << "\n"; return 2; }
    std::cout << run - failed << "/" << run << " cases passed, " << g_checks << " checks\n";
    return failed == 0 ? 0 : 1;
}
