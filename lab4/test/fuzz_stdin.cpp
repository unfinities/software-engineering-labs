// Native driver for the same harness entry point used by libFuzzer.
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>

extern "C" int LLVMFuzzerTestOneInput(const uint8_t* data, size_t size);

int main() {
  size_t count = 0;
  for (std::string input; std::getline(std::cin, input); ++count) {
    try {
      LLVMFuzzerTestOneInput(reinterpret_cast<const uint8_t*>(input.data()), input.size());
    } catch (const std::logic_error& error) {
      std::cerr << "case=" << count << " " << error.what() << '\n';
      std::abort();
    }
  }
  std::cout << "PASS " << count << " inputs\n";
}
