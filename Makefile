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

VERSION := v0.10.0
#$(shell git rev-parse --short HEAD)

SHELL_PREFIX := PUID=$(PUID) PGID=$(PGID) VERSION=$(VERSION) HOST_UID=$(HOST_UID) HOST_GID=$(HOST_GID) HOST_DISPLAY=$(HOST_DISPLAY) HOST_XAUTHORITY=$(HOST_XAUTHORITY) HOST_SSH_AUTH_SOCK=$(HOST_SSH_AUTH_SOCK) HOST_DATA="$(HOST_DATA)"

.PHONY: help run build generate check-profile check-rebuild

# `make run <profile>`: the word after `run` is a profile name, not a target
ifeq ($(firstword $(MAKECMDGOALS)),run)
PROFILE := $(wordlist 2,$(words $(MAKECMDGOALS)),$(MAKECMDGOALS))
ifneq ($(PROFILE),)
ifneq ($(words $(PROFILE)),1)
$(error Give only one profile: make run <profile>)
endif
ifneq ($(filter $(PROFILE),help run build generate check-profile check-rebuild),)
$(error '$(PROFILE)' is a Make target, not a profile)
endif
.PHONY: $(PROFILE)
$(eval $(PROFILE):;@:)
endif
endif

help:
	@echo "Usage: make [target]"
	@echo "       make run [profile]"
	@echo ""
	@echo "Targets:"
	@echo "  run       Build if the app list changed, then start the launcher"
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
	@python3 $(SCRIPT_DIR)/utils/profiles.py --installed > $(SENTINEL)
	@echo "==> Image saved to $(SCRIPT_DIR)/researcher-deskless-$(VERSION).tar.gz"

# Fail on a wrong profile before spending time on a build
check-profile:
	@python3 $(SCRIPT_DIR)/utils/profiles.py $(PROFILE) >/dev/null

check-rebuild:
	@CURRENT=$$(python3 $(SCRIPT_DIR)/utils/profiles.py --installed); \
	LAST=$$(cat $(SENTINEL) 2>/dev/null || echo ''); \
	if [ "$$CURRENT" != "$$LAST" ]; then \
		echo "==> List of apps in config.yaml changed, rebuilding..."; \
		$(MAKE) build; \
	else \
		echo "==> List of apps in config.yaml unchanged, skipping rebuild."; \
	fi

run: check-profile check-rebuild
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
	@python3 $(SCRIPT_DIR)/utils/generate-compose.py $(PROFILE)
	APPS="$$(python3 $(SCRIPT_DIR)/utils/profiles.py $(PROFILE))" && export APPS && \
	$(SHELL_PREFIX) docker compose up && $(SHELL_PREFIX) docker compose down

.DEFAULT_GOAL := help
