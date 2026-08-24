PYTHON := python3
export PYTHONPATH := src

.PHONY: test gameday up down

test:
	$(PYTHON) -m unittest discover -s tests -v

gameday:
	./scripts/gameday.sh

up:
	docker compose up -d --wait --build

down:
	docker compose down -v --remove-orphans
