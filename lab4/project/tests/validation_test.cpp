#include "market/security.h"
#include "market/error.h"
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
int main() {
  int checks = 0;
  auto require = [&](bool value) {
    if (!value) throw std::runtime_error("validation boundary failed");
    ++checks;
  };
  for (const auto& [input, expected] : {
       std::pair{"0.01", 1LL}, {"1", 100LL}, {"1.2", 120LL},
       {"1.23", 123LL}, {"99999.99", 9999999LL}, {"00001.00", 100LL}}) {
    require(market::ParseMoney(input) == expected);
  }
  for (const std::string input : {"", "0", "-1", ".1", "1.", "1.234", "1..0",
       "nan", "1e2", "100000", "99999999", " 1", "1 ", "1a", "+1"}) {
    bool denied = false;
    try { market::ParseMoney(input); }
    catch (const market::Error& e) { denied = e.kind == market::ErrorKind::kInput; }
    require(denied);
  }
  require(market::DateStart("1970-01-01") == -28800);
  require(market::DateStart("2024-02-29") + 86400 == market::DateStart("2024-03-01"));
  for (const std::string input : {"2026-02-29", "2026-13-01", "2026-00-01",
       "2026-01-00", "2026-04-31", "1969-12-31", "2101-01-01", "2026/01/01", ""}) {
    bool denied = false;
    try { market::DateStart(input); }
    catch (const market::Error& e) { denied = e.kind == market::ErrorKind::kInput; }
    require(denied);
  }
  std::cout << "PASS " << checks << " validation cases (21 price + 11 date)\n";
}
