.PHONY: build test format check review

build:
	@if [ -f CMakeLists.txt ] && command -v cmake >/dev/null 2>&1; then \
		cmake -S . -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON && cmake --build build; \
	else mkdir -p build && clang++ -std=c++20 -Wall -Wextra -Wpedantic -Werror -Isrc $$(find src -name '*.cpp') -o build/app; fi

test:
	@if [ -f build/CTestTestfile.cmake ] && command -v ctest >/dev/null 2>&1; then ctest --test-dir build --output-on-failure; \
	else for t in build/*_test; do [ -x "$$t" ] || continue; "$$t" || exit $$?; done; fi

format:
	@rail format --write
check:
	@rail check
review:
	@rail review
