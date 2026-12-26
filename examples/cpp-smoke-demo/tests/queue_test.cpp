#include <cstdio>
#include <stdexcept>

#include "task_queue.hpp"

namespace {
void require(bool condition, const char* reason) {
  if (!condition) {
    throw std::runtime_error(reason);
  }
}
}  // namespace

int main() try {
  TaskQueue disabled(0);
  require(!disabled.enqueue(1), "zero capacity");
  TaskQueue queue(2);
  require(!queue.take(), "empty queue");
  require(queue.enqueue(7) && queue.enqueue(8), "fill queue");
  require(!queue.enqueue(9), "reject overflow");
  require(queue.take() == 7, "oldest task first");
  require(queue.enqueue(10), "reuse freed capacity");
  require(queue.take() == 8 && queue.take() == 10, "FIFO after overflow");
  require(!queue.take(), "empty after drain");
} catch (const std::exception& error) {
  std::fprintf(stderr, "%s\n", error.what());
  return 1;
}
