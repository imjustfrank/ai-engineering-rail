#include <cassert>
#include <iostream>

#include "mod_a/text.hpp"

int main() {
  assert(mod_a::capitalize("hello") == "Hello");
  assert(mod_a::capitalize("").empty());
  assert(mod_a::dedupe_spaces("hello   world") == "hello world");
  assert(mod_a::dedupe_spaces("  a   b  ") == " a b ");
  std::cout << "[PASS] mod_a_test (4/4)\n";
  return 0;
}
