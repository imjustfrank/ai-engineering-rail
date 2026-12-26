.PHONY: build test format check review

build:
	uv sync
test:
	uv run pytest
format:
	rail format --write
check:
	rail check
review:
	rail review
