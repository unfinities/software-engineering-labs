// libFuzzer checks the actual production validation functions.
#include "market/security.h"
#include "market/error.h"
#include <cstdint>
#include <stdexcept>
#include <string>
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
  std::string input(reinterpret_cast<const char*>(data), size);
  try {
    auto value = market::ParseMoney(input);
    if (value < 1 || value > 9999999) throw std::logic_error("price outside legal range");
  } catch (const market::Error& error) {
    if (error.kind != market::ErrorKind::kInput) throw;
  }
  try {
    auto epoch = market::DateStart(input);
    // 1970-01-01 through 2100-12-31, at midnight UTC+8.
    if (epoch < -28800 || epoch > 4133865600LL || (epoch + 28800) % 86400 != 0) {
      throw std::logic_error("date outside legal range or not midnight UTC+8");
    }
  } catch (const market::Error& error) {
    if (error.kind != market::ErrorKind::kInput) throw;
  }
  return 0;
}
