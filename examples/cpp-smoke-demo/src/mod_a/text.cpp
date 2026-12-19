#include "mod_a/text.hpp"

#include <cctype>

namespace mod_a {

std::string capitalize(const std::string& text) {
  if (text.empty()) {
    return "";
  }
  std::string result = text;
  const auto first = static_cast<unsigned char>(result[0]);
  result[0] = static_cast<char>(std::toupper(first));
  return result;
}

std::string dedupe_spaces(const std::string& text) {
  std::string result;
  result.reserve(text.size());
  bool prev_space = false;
  for (const char ch : text) {
    if (ch == ' ') {
      if (!prev_space) {
        result.push_back(ch);
      }
      prev_space = true;
    } else {
      result.push_back(ch);
      prev_space = false;
    }
  }
  return result;
}

}  // namespace mod_a
