.PHONY: up down build logs test migrate make-migration shell

up:
	docker-compose up -d

down:
	docker-compose down

build:
	docker-compose up --build -d

logs:
	docker-compose logs -f app

test:
	docker-compose exec app pytest tests/ -v

migrate:
	docker-compose exec app alembic upgrade head

make-migration:
	docker-compose exec app alembic revision --autogenerate -m "$(name)"

shell:
	docker-compose exec app bash
