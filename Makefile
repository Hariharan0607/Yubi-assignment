IMAGE ?= yieldforge
.PHONY: run test api freeze check-pins

check-pins:
	@if grep -vE '^[[:space:]]*(#|$$)' requirements.txt | grep -qv '=='; then echo "requirements.txt has unpinned entries -> run: make freeze"; exit 1; fi

run: check-pins
	docker build -t $(IMAGE) .
	docker run --rm $(IMAGE)

test: check-pins
	docker build -t $(IMAGE) .
	docker run --rm $(IMAGE) pytest --cov=src -q

api:
	docker run --rm -p 8000:8000 $(IMAGE) uvicorn src.api.main:app --host 0.0.0.0 --port 8000

freeze:
	python3.12 -m venv .freeze && .freeze/bin/pip install -r requirements.in && .freeze/bin/pip freeze > requirements.txt && rm -rf .freeze
