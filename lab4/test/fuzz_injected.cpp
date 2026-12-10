#include "../analyze/injected/defects.h"

#include <cstddef>
#include <cstdint>
#include <stdexcept>

extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
  if (size != 2 || data[0] < '0' || data[0] > '9' || data[1] < '0' || data[1] > '9') {
    return 0;
  }
  const unsigned whole_yuan = 10 * (data[0] - '0') + (data[1] - '0');
  const unsigned expected = 1 + (data[0] != '0');
  if (loyalty_points(whole_yuan) != expected) {
    throw std::logic_error("B01 loyalty threshold mismatch");
  }
  return 0;
}
