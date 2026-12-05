#include "market/service.h"
#include "market/security.h"
#include <filesystem>
#include <iostream>
#include <stdexcept>
int main() {
  using namespace market;
  auto path = std::filesystem::temp_directory_path() / ("market-integration-" + RandomId());
  {
    Service s(path);
    auto secret = RandomId();
    s.Register("admin_integration", secret, s.BootstrapInvite());
    s.Register("seller_integration", secret);
    s.Register("buyer_integration", secret);
    auto admin=s.Login("admin_integration", secret);
    auto seller=s.Login("seller_integration", secret);
    auto buyer=s.Login("buyer_integration", secret);
    auto run=[&](const Session& actor, const std::string& action,
                 const std::string& id, const Row& fields=Row{}) {
      return s.Execute(actor.token, {action,id,RandomId(),fields});
    };
    auto id=run(seller,"save","",{{"title","Integration book"},{"category","book"},
      {"description","Clean"},{"quality","good"},{"price","10.00"},{"location","library"}});
    run(seller,"submit",id);run(admin,"approve",id);
    if(s.Items("",Search{}).size()!=1) throw std::runtime_error("catalog");
    auto reservation=run(buyer,"reserve",id,{{"contact",RandomId()}});
    run(seller,"accept",reservation,{{"contact",RandomId()}});
    run(seller,"complete",reservation,{{"confirmed","yes"}});
    if(s.Item(seller.token,id).at("status")!="sold") throw std::runtime_error("state");
    if(s.Reservation(buyer.token,reservation).contains("seller_contact"))
      throw std::runtime_error("privacy");
    if(s.Logs(admin.token,{}).size()<9) throw std::runtime_error("audit");
    if(s.Statistics(admin.token,Today(),Today()).back().at("value")!="10.00")
      throw std::runtime_error("statistics");
    Database db(path/"market.sqlite3");
    if(db.Query("SELECT status FROM reservations")[0].at("status")!="completed")
      throw std::runtime_error("persistence");
  }
  std::filesystem::remove_all(path);
  std::cout << "PASS integration: authentication -> catalog -> moderation -> reservation"
               " -> statistics -> audit -> SQLite persistence; contact privacy\n";
}
