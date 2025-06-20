#!/bin/bash

set -e

echo "🧱 Uruchamiam bazę danych PostgreSQL w kontenerze..."
docker-compose up -d

echo "⏳ Czekam 5 sekund, aż baza się uruchomi..."
sleep 5

# Aktywuj virtualenv (zmień ścieżkę jeśli masz inną)
# source ../.venv/bin/activate

# Migracje (na wszelki wypadek)
poetry run python manage.py migrate

# Załaduj dane, jeśli istnieją
if [ -f data.json ]; then
  echo "📥 Ładowanie danych z data.json..."
  poetry run python manage.py loaddata data.json
else
  echo "⚠️  Plik data.json nie istnieje — pomijam loaddata"
fi

# Cleanup po Ctrl+C
function cleanup {
  echo -e "\n🧪 Zrzut danych do data.json..."
  poetry run python manage.py dumpdata > data.json

  echo "🧹 Wyłączam i czyszczę kontener PostgreSQL..."
  docker-compose down

  echo "✅ Zakończono."
  exit 0
}

trap cleanup SIGINT

# Uruchom Django
echo "🚀 Uruchamiam serwer Django..."
poetry run python manage.py runserver
