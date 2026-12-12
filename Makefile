SCRIPT_DIR := $(shell pwd)

HOST_UID := $(shell id -u)
HOST_GID := $(shell id -g)

HOST_DISPLAY := $(DISPLAY)
HOST_XAUTHORITY := $(XAUTHORITY)
HOST_SSH_AUTH_SOCK := $(SSH_AUTH_SOCK)
HOST_DATA := $(SCRIPT_DIR)/data

# The container user is always UID/GID 1000, on purpose: files on the drive keep
# the same owner on every machine, and one image works on every host.
# Do not switch this to $(shell id -u) / $(shell id -g).
PUID := 1000
PGID := 1000

SENTINEL := $(SCRIPT_DIR)/.last-build

# pigz compresses on all CPU cores; its output is ordinary gzip
COMPRESS := $(shell command -v pigz 2>/dev/null || echo gzip)

VERSION := v0.6.0
#$(shell git rev-parse --short HEAD)

SHELL_PREFIX := PUID=$(PUID) PGID=$(PGID) VERSION=$(VERSION) HOST_UID=$(HOST_UID) HOST_GID=$(HOST_GID) HOST_DISPLAY=$(HOST_DISPLAY) HOST_XAUTHORITY=$(HOST_XAUTHORITY) HOST_SSH_AUTH_SOCK=$(HOST_SSH_AUTH_SOCK) HOST_DATA="$(HOST_DATA)"

.PHONY: help run build generate check-rebuild

help:
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  run       Build if config changed, then start the launcher"
	@echo "  build     Generate compose, build image and save to tar"
	@echo "  generate  Generate compose.yaml and Dockerfile from config.yaml"
	@echo "  help      Show this help message"

generate:
	@echo "==> Generating compose.yaml..."
	@python3 $(SCRIPT_DIR)/utils/generate-compose.py
	@echo "==> Generating Dockerfile..."
	@python3 $(SCRIPT_DIR)/utils/generate-dockerfile.py

build: generate
	mkdir -p ./data
	$(SHELL_PREFIX) docker compose build
	docker save researcher-deskless:$(VERSION) | $(COMPRESS) > $(SCRIPT_DIR)/researcher-deskless-$(VERSION).tar.gz
	@grep -v '^\s*#' $(SCRIPT_DIR)/config.yaml | grep -v '^\s*$$' > $(SENTINEL)
	@echo "==> Image saved to $(SCRIPT_DIR)/researcher-deskless-$(VERSION).tar.gz"

check-rebuild:
	@CURRENT=$$(grep -v '^\s*#' $(SCRIPT_DIR)/config.yaml | grep -v '^\s*$$'); \
	LAST=$$(cat $(SENTINEL) 2>/dev/null || echo ''); \
	if [ "$$CURRENT" != "$$LAST" ]; then \
		echo "==> List of apps in config.yaml changed, rebuilding..."; \
		$(MAKE) build; \
	else \
		echo "==> List of apps in config.yaml unchanged, skipping rebuild."; \
	fi

run: check-rebuild
	mkdir -p data/
	@if ! docker image inspect researcher-deskless:$(VERSION) >/dev/null 2>&1; then \
		if [ -f $(SCRIPT_DIR)/researcher-deskless-$(VERSION).tar.gz ]; then \
			echo "==> Loading image..."; \
			docker load < $(SCRIPT_DIR)/researcher-deskless-$(VERSION).tar.gz; \
		else \
			echo "ERROR: image not loaded and researcher-deskless-$(VERSION).tar.gz not found. Run 'make build' first."; \
			exit 1; \
		fi \
	fi
	xhost +local:docker
	$(SHELL_PREFIX) docker compose up && $(SHELL_PREFIX) docker compose down

.DEFAULT_GOAL := help
