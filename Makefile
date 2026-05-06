.PHONY: help install run clean

help:
	@echo "Available targets:"
	@echo "  install  - Install dependencies using uv"
	@echo "  run      - Run the Streamlit application"
	@echo "  clean    - Remove virtual environment and cache files"

install:
	uv venv
	uv pip install streamlit openai python-dotenv pyyaml

run:
	@PORT=$$(grep -A 1 "^server:" config.yaml | grep "port:" | awk '{print $$2}'); \
	if [ -z "$$PORT" ]; then PORT=8501; fi; \
	echo "Starting Streamlit on port $$PORT..."; \
	uv run streamlit run app.py --server.port=$$PORT

clean:
	rm -rf .venv
	rm -rf __pycache__
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

# Made with Bob
