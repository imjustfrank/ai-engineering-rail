.PHONY: build test format check review

build:
	npm run build

test:
	npm test

format:
	rail format --write

check:
	rail check

review:
	rail review
