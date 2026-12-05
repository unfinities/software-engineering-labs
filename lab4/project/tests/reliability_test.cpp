#include "market/service.h"
#include "market/security.h"
#include <filesystem>
#include <iostream>
#include <string>
int main() {
  using namespace market;
  auto directory = std::filesystem::temp_directory_path() / ("market-reliability-" + RandomId());
  int failures = 0;
  {
    Service service(directory / "encoding");
    auto secret = RandomId();
    service.Register("encoding_user", secret);
    auto actor = service.Login("encoding_user", secret);
    bool rejected = false;
    try {
      service.Execute(actor.token, {"save", "", RandomId(), {{"title", std::string(1, '\xff')}}});
    } catch (const Error& error) { rejected = error.kind == ErrorKind::kInput; }
    if (!rejected || !service.Items(actor.token, Search{"mine"}).empty()) {
      std::cout << "FAIL R1: invalid UTF-8 persisted instead of input rejection\n";
      ++failures;
    } else { std::cout << "PASS R1: invalid UTF-8 rejected without persistence\n"; }
  }
  auto path = directory / "locked.sqlite3";
  {
    Database blocker(path);
    blocker.Script("PRAGMA journal_mode=DELETE; BEGIN EXCLUSIVE;");
    bool rejected = false;
    try { Database candidate(path); }
    catch (const Error&) { rejected = true; }
    if (!rejected) { ++failures; std::cout << "FAIL R2: lock setup\n"; }
    blocker.Exec("ROLLBACK");
  }
  std::error_code error;
  if (!std::filesystem::remove(path, error) || error) {
    std::cout << "FAIL R2: failed constructor retained SQLite file handle\n";
    ++failures;
  } else { std::cout << "PASS R2: failed constructor released SQLite handle\n"; }
  if (failures == 0) std::filesystem::remove_all(directory);
  return failures ? 1 : 0;
}
