.PHONY: help uv-install setup sync run-hide run-extract clean

help:
	@echo "Comandos disponibles:"
	@echo "  make uv-install     # Instala uv (gestor de paquetes)"
	@echo "  make setup          # Crea venv y sincroniza dependencias con uv"
	@echo "  make sync           # Re-sincroniza dependencias con uv"
	@echo "  make run-hide       # Oculta un mensaje en una imagen"
	@echo "  make run-extract    # Extrae un mensaje de una imagen"
	@echo "  make clean          # Limpia artefactos generados"

# Instalación de uv (macOS/Linux). Requiere curl.
uv-install:
	@curl -fsSL https://astral.sh/uv/install.sh | sh
	@echo "Asegúrate de tener uv en el PATH. En macOS (zsh): echo '\nexport PATH=\"$$HOME/.local/bin:$$PATH\"' >> $$HOME/.zshrc"

setup:
	uv venv
	uv sync

sync:
	uv sync

# Variables de ejemplo (pueden sobreescribirse al invocar make)
IMG ?= imagen_portadora.bmp
OUT_IMG ?= imagen_con_mensaje.bmp
TEXT ?=
FILE ?=

run-hide:
	@if [ -z "$(TEXT)" ] && [ -z "$(FILE)" ]; then \
		echo "Debes proporcionar TEXT=\"mensaje\" o FILE=\"ruta.txt\""; \
		exit 1; \
	fi
	. .venv/bin/activate && \
	python main.py hide --image "$(IMG)" --out "$(OUT_IMG)" $(if $(TEXT),--text "$(TEXT)",) $(if $(FILE),--file "$(FILE)",)

OUT_TXT ?= mensaje_extraido.txt
LEN_CHARS ?=

run-extract:
	. .venv/bin/activate && \
	python main.py extract --image "$(OUT_IMG)" $(if $(LEN_CHARS),--length-chars $(LEN_CHARS),) $(if $(OUT_TXT),--out "$(OUT_TXT)",)

clean:
	rm -rf __pycache__ .pytest_cache *.pyc *.pyo *.pyd *.log *.lock


