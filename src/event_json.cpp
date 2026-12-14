#include "event_json.hpp"
#include <iomanip>
#include <sstream>

namespace accessnode {

std::string escapeJson(const std::string& s) {
    std::ostringstream out;
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out << '\\' << static_cast<char>(c); }
        else if (c < 0x20) { out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << static_cast<unsigned>(c) << std::dec; }
        else { out << static_cast<char>(c); }
    }
    return out.str();
}

std::string formatUtc(std::time_t t) {
    std::tm utc{};
#if defined(_WIN32)
    gmtime_s(&utc, &t);
#else
    gmtime_r(&t, &utc);
#endif
    std::ostringstream out;
    out << std::put_time(&utc, "%Y-%m-%dT%H:%M:%SZ");
    return out.str();
}

std::string uuid4(std::mt19937_64& rng) {
    std::uniform_int_distribution<unsigned> hex(0, 15);
    std::string s = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx";
    for (auto& c : s) {
        if (c == 'x') c = "0123456789abcdef"[hex(rng)];
        else if (c == 'y') c = "89ab"[hex(rng) % 4];
    }
    return s;
}

std::string publishedBadgeId(const std::string& badgeId, const std::string& decision) {
    return decision == "BADGE_INVALID" ? std::string("INVALID") : badgeId;
}

std::string buildEventJson(const std::string& eventId, const std::string& badgeId,
                           const std::string& decision, const std::string& timestampUtc,
                           bool doorOpen) {
    return "{\"version\":1,\"event_id\":\"" + escapeJson(eventId)
        + "\",\"badge_id\":\"" + escapeJson(publishedBadgeId(badgeId, decision))
        + "\",\"timestamp\":\"" + escapeJson(timestampUtc)
        + "\",\"door_state\":\"" + (doorOpen ? "open" : "closed")
        + "\",\"decision\":\"" + escapeJson(decision) + "\"}";
}

}  // namespace accessnode
