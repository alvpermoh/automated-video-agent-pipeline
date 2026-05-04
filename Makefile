.PHONY: up down build restart logs clean

# Levanta los contenedores en segundo plano
up:
	docker-compose up -d

# Apaga y elimina los contenedores
down:
	docker-compose down

# Reconstruye la imagen de Docker (útil si cambias el requirements.txt)
build:
	docker-compose build

# Apaga, reconstruye y vuelve a levantar todo limpio
restart: down build up

# Muestra los logs en tiempo real
logs:
	docker-compose logs -f

# Apaga todo y limpia volúmenes o redes huérfanas (para empezar de cero)
clean:
	docker-compose down -v --remove-orphans