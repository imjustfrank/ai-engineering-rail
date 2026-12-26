#pragma once

#include <cstddef>
#include <deque>
#include <optional>

class TaskQueue {
 public:
  explicit TaskQueue(std::size_t capacity) : capacity_(capacity) {}

  [[nodiscard]] bool enqueue(int id) {
    if (pending_.size() >= capacity_) {
      return false;
    }
    pending_.push_back(id);
    return true;
  }

  [[nodiscard]] std::optional<int> take() {
    if (pending_.empty()) {
      return std::nullopt;
    }
    const int id = pending_.front();
    pending_.pop_front();
    return id;
  }

 private:
  std::size_t capacity_;
  std::deque<int> pending_;
};
