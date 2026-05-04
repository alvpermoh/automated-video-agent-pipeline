@echo off
IF "%1"=="up" (
    docker-compose up -d
) ELSE IF "%1"=="down" (
    docker-compose down
) ELSE IF "%1"=="build" (
    docker-compose build
) ELSE IF "%1"=="restart" (
    docker-compose down
    docker-compose build
    docker-compose up -d
) ELSE IF "%1"=="logs" (
    docker-compose logs -f
) ELSE IF "%1"=="clean" (
    docker-compose down -v --remove-orphans
) ELSE (
    echo Uso: make [comando]
    echo Comandos disponibles: up, down, build, restart, logs, clean
)
