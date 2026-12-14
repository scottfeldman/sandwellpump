TINYGO ?= ../../tools/tinygo/bin/tinygo
TARGET ?= pico
export GOCACHE ?= ../../.cache/go-build
export TINYGOCACHE ?= ../../.cache/tinygo
# TinyGo 0.45 wants Go 1.26–1.27
export PATH := $(HOME)/.local/share/mise/installs/go/1.27.4/bin:$(PATH)

.PHONY: build flash size clean

build:
	mkdir -p $(GOCACHE) $(TINYGOCACHE)
	$(TINYGO) build -target=$(TARGET) -o pump_driver.uf2 .

flash:
	mkdir -p $(GOCACHE) $(TINYGOCACHE)
	$(TINYGO) flash -target=$(TARGET) .

size:
	mkdir -p $(GOCACHE) $(TINYGOCACHE)
	$(TINYGO) build -target=$(TARGET) -size short -o /tmp/pump_driver.elf .

clean:
	rm -f pump_driver.uf2
