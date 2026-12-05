// Independent negative-control fuzz target; never a production source.
#include "../analyze/injected/defects.h"
#include <cstddef>
#include <cstdint>
extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size) {
  if (size >= 2 && data[0] == 'C' && data[1] == 'M') {
    volatile int result = first_byte(nullptr);
    (void)result;
  }
  return 0;
}
