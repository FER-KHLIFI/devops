#pragma once
// Serialization of the MQTT event (interface REQ-I01), independent of libmosquitto
// so that it can be unit-tested on any PC.
#include <ctime>
#include <random>
#include <string>

namespace accessnode {

std::string escapeJson(const std::string& s);
std::string formatUtc(std::time_t t);           // 2026-12-14T10:00:00Z
std::string uuid4(std::mt19937_64& rng);        // RFC 4122 version 4
// Badge id published on the wire: invalid reads are never forwarded verbatim.
std::string publishedBadgeId(const std::string& badgeId, const std::string& decision);
std::string buildEventJson(const std::string& eventId, const std::string& badgeId,
                           const std::string& decision, const std::string& timestampUtc,
                           bool doorOpen);

}  // namespace accessnode
