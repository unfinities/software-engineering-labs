#include "market/security.h"
#include "market/error.h"
#include <chrono>
namespace market {
int64_t ParseMoney(const std::string& input) {
  if (input.empty() || input.size() > 8) {
    throw Error(ErrorKind::kInput, "价格须为 0.01 至 99999.99 元，最多两位小数");
  }
  int64_t whole = 0, fraction = 0;
  int decimals = -1;
  bool digit = false;
  for (char ch : input) {
    if (ch == '.' && decimals == -1 && digit) {
      decimals = 0;
      continue;
    }
    if (ch < '0' || ch > '9' || decimals >= 2) {
      throw Error(ErrorKind::kInput, "价格格式错误，最多两位小数");
    }
    digit = true;
    if (decimals < 0) {
      whole = whole * 10 + ch - '0';
    } else {
      fraction = fraction * 10 + ch - '0';
      ++decimals;
    }
  }
  if (decimals == 0) {
    throw Error(ErrorKind::kInput, "小数点后须填写数字");
  }
  if (decimals == 1) {
    fraction *= 10;
  }
  int64_t value = whole * 100 + fraction;
  if (value < 1 || value > 9999999) {
    throw Error(ErrorKind::kInput, "价格超出 0.01 至 99999.99 元范围");
  }
  return value;
}

int64_t DateStart(const std::string& date) {
  if (date.size() != 10 || date[4] != '-' || date[7] != '-') {
    throw Error(ErrorKind::kInput, "日期格式应为 YYYY-MM-DD");
  }
  for (size_t i = 0; i < date.size(); ++i) {
    if (i != 4 && i != 7 && (date[i] < '0' || date[i] > '9')) {
      throw Error(ErrorKind::kInput, "日期含非法字符");
    }
  }
  int year = std::stoi(date.substr(0, 4));
  unsigned month = std::stoul(date.substr(5, 2));
  unsigned day = std::stoul(date.substr(8, 2));
  std::chrono::year_month_day value{std::chrono::year(year), std::chrono::month(month),
                                    std::chrono::day(day)};
  if (year < 1970 || year > 2100 || !value.ok()) {
    throw Error(ErrorKind::kInput, "日期无效，年份应在 1970 至 2100 之间");
  }
  auto seconds = std::chrono::sys_days(value).time_since_epoch();
  return std::chrono::duration_cast<std::chrono::seconds>(seconds).count() - 28800;
}

}
