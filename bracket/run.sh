#!/bin/bash
set -e

DATA_DIR="./.pg/pgdata"
DUMP_FILE="data.json"

if [ ! -d "$DATA_DIR/base" ]; then
  echo "🧱 Pierwsze uruchomienie: brak danych w pgdata — uruchamiam pełne setup..."
  docker-compose up -d

  echo "⏳ Czekam 5 sekund, aż baza się uruchomi..."
  sleep 5

  poetry install
  poetry run python manage.py migrate

  if [ -f "$DUMP_FILE" ]; then
    echo "📥 Ładowanie danych z $DUMP_FILE..."
    poetry run python manage.py loaddata "$DUMP_FILE"
  else
    echo "⚠️  Brak pliku $DUMP_FILE — pomijam loaddata"
  fi
else
  echo "📦 Dane pgdata istnieją — pomijam migracje i loaddata"
  docker-compose up -d
  sleep 5
fi

# Cleanup po Ctrl+C
function cleanup {
  echo -e "\n🧪 Zrzut danych do data.json..."
  poetry run python manage.py dumpdata > $DUMP_FILE

  echo "🧹 Wyłączam i czyszczę kontener PostgreSQL..."
  docker-compose down

  echo "✅ Zakończono."
  exit 0
}

trap cleanup SIGINT

# Uruchom Django
echo "🚀 Uruchamiam serwer Django..."
poetry run python manage.py runserver
