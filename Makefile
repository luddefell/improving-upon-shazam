PYTHON ?= python3
APP_DIR := application
VENV_PYTHON := $(APP_DIR)/.venv/bin/python
APP_PYTHON ?= $(abspath $(VENV_PYTHON))

.PHONY: setup setup-ml dev index demo test backend frontend gpu-up gpu-down

setup:
	$(PYTHON) -m venv $(APP_DIR)/.venv
	"$(VENV_PYTHON)" -m pip install --upgrade pip
	"$(VENV_PYTHON)" -m pip install -r $(APP_DIR)/requirements-dev.txt
	cd $(APP_DIR)/frontend-carbon && npm ci

setup-ml:
	"$(VENV_PYTHON)" -m pip install -r $(APP_DIR)/requirements-ml.txt

dev:
	"$(APP_PYTHON)" $(APP_DIR)/scripts/dev.py

index:
	cd $(APP_DIR) && "$(APP_PYTHON)" scripts/index_catalog.py

demo:
	cd $(APP_DIR) && "$(APP_PYTHON)" scripts/make_demo_clip.py

test:
	cd $(APP_DIR) && "$(APP_PYTHON)" -m pytest tests -q
	cd $(APP_DIR) && "$(APP_PYTHON)" -m py_compile song_detective/*.py scripts/*.py
	cd $(APP_DIR)/frontend-carbon && npm run lint
	cd $(APP_DIR)/frontend-carbon && npm run build

backend:
	cd $(APP_DIR) && "$(APP_PYTHON)" -m uvicorn song_detective.api:app --reload --port 8000

frontend:
	cd $(APP_DIR)/frontend-carbon && npm run dev

gpu-up:
	docker compose -f docker-compose.gpu.yml up --build

gpu-down:
	docker compose -f docker-compose.gpu.yml down
