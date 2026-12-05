// libFuzzer checks the actual production validation functions.
#include "market/security.h"
#include "market/error.h"
#include <cstdint>
#include <cstdlib>
#include <string>
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
  std::string input(reinterpret_cast<const char*>(data), size);
  try {
    auto value = market::ParseMoney(input);
    if (value < 1 || value > 9999999) std::abort();
  } catch (const market::Error&) {}
  try {
    auto epoch = market::DateStart(input);
    if (epoch < -28800 || epoch > 4133894400LL) std::abort();
  } catch (const market::Error&) {}
  return 0;
}
