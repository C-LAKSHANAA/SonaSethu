.PHONY: mock docker-up docker-down test test-web test-e2e help

help:
	@echo "SonaSetu development targets:"
	@echo "  make mock         - Start OpenAPI mock server on port 4010"
	@echo "  make docker-up    - Start full stack with Docker Compose"
	@echo "  make docker-down  - Stop Docker Compose stack"
	@echo "  make test         - Run Python tests (ledger, finegold, analytics, documents)"
	@echo "  make test-web     - Run TypeScript tests"
	@echo "  make test-e2e     - Run Playwright end-to-end tests"

mock:
	npx @stoplight/prism-cli mock contracts/openapi.yaml -p 4010

docker-up:
	docker-compose -f infra/docker-compose.yml up -d

docker-down:
	docker-compose -f infra/docker-compose.yml down

test:
	pytest services/ledger tests/ -v

test-web:
	cd apps/web && npm run test

test-e2e:
	npx playwright test tests/e2e/

docker-compose.yml:
	@echo "Docker Compose file is at infra/docker-compose.yml"
