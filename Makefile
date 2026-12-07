.PHONY: install seed run test
install:
	pip install -e ".[dev]"
seed:
	python -m app.seed
run:
	uvicorn app.main:app --reload
test:
	pytest
