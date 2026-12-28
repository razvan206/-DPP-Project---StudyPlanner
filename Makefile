VENV := .venv

ifeq ($(OS),Windows_NT)
SYSTEM_PYTHON ?= python
PYTHON := $(VENV)/Scripts/python
else
SYSTEM_PYTHON ?= python3
PYTHON := $(VENV)/bin/python
endif

INSTALLED := $(VENV)/installed.txt

.DEFAULT_GOAL := help
.PHONY: help install web console test

help:
	@echo "make install  - creeaza mediul virtual si instaleaza dependentele"
	@echo "make web      - porneste aplicatia web"
	@echo "make console  - porneste aplicatia din consola"
	@echo "make test     - ruleaza testele"

$(INSTALLED): requirements.txt
	$(SYSTEM_PYTHON) -m venv $(VENV)
	$(PYTHON) -m pip install -r requirements.txt
	@echo ok > $(INSTALLED)

install: $(INSTALLED)

web: install
	$(PYTHON) -m streamlit run app.py

console: install
	$(PYTHON) main.py

test: install
	$(PYTHON) -m pytest
