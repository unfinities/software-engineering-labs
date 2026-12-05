#ifndef MARKET_ERROR_H_
#define MARKET_ERROR_H_
#include <stdexcept>
#include <string>
namespace market {
enum class ErrorKind { kInput, kAuth, kForbidden, kConflict, kStorage, kProcessing };

class Error : public std::runtime_error {
 public:
  Error(ErrorKind kind, const std::string& message) : std::runtime_error(message), kind(kind) {}
  ErrorKind kind;
};

}
#endif
