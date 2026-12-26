.PHONY: build test check format review
build:
	cmake -S . -B build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
	cmake --build build
test: build
	ctest --test-dir build --output-on-failure --no-tests=error
check review:
	rail $@
format:
	rail format --write
