#include <cassert>
#include <iostream>

#include "index.hpp"

int main() {
  assert(smoke::greet("rail") == "hello, rail");
  std::cout << "[PASS] smoke_test (1/1)\n";
  return 0;
}
