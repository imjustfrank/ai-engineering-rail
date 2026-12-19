#include "mod_b/math.hpp"

#include <stdexcept>

namespace mod_b {

double sum(const std::vector<double>& values) {
  double total = 0.0;
  for (const double value : values) {
    total += value;
  }
  return total;
}

double mean(const std::vector<double>& values) {
  if (values.empty()) {
    throw std::invalid_argument("Cannot compute mean of an empty vector");
  }
  return sum(values) / static_cast<double>(values.size());
}

}  // namespace mod_b
