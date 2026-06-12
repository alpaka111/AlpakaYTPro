PYTHON ?= python3

.PHONY: run icons build build-win-info clean

run:
	$(PYTHON) app.py

icons:
	$(PYTHON) scripts/generate_icon_assets.py

build:
	./build_app.sh

build-win-info:
	@echo "Windows build localnie wymaga Windowsa albo workflow GitHub Actions."

clean:
	rm -rf build dist __pycache__ scripts/__pycache__
