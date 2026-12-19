#include <cassert>
#include <cmath>
#include <iostream>
#include <stdexcept>
#include <vector>

#include "mod_b/math.hpp"

int main() {
  assert(mod_b::sum({}) == 0.0);
  assert(std::fabs(mod_b::sum({1.5, 2.5, 3.0}) - 7.0) < 1e-9);
  assert(std::fabs(mod_b::mean({2.0, 4.0, 6.0}) - 4.0) < 1e-9);

  bool threw = false;
  try {
    (void)mod_b::mean({});
  } catch (const std::invalid_argument&) {
    threw = true;
  }
  assert(threw);

  std::cout << "[PASS] mod_b_test (4/4)\n";
  return 0;
}
