#!/bin/bash
set -e

# Define colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

DUMP_FILE="data.json"
RELOAD=false

# Parse command-line arguments
for arg in "$@"; do
  case $arg in
    -r|--reload)
      RELOAD=true
      shift
      ;;
    *)
      ;;
  esac
done

# Check for .env file
if [ ! -f ".env" ]; then
  echo -e "${YELLOW}Warning: .env file not found. Creating a default one...${NC}"
  cat > .env <<EOL
# Database
POSTGRES_USER=admin
POSTGRES_PASSWORD=admin
POSTGRES_DB=bracketDB

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
EOL
  echo -e "${GREEN}Default .env file created. Please review and edit it before production use.${NC}"
fi

# Fix permissions for volumes
echo -e "${YELLOW}Setting up directory permissions...${NC}"
mkdir -p ./pgdata ./redis_data
chmod -R 755 ./pgdata ./redis_data

# Cleanup on Ctrl+C
function cleanup {
  echo -e "\n🧪 Dumping data to ${DUMP_FILE}..."
  docker-compose exec web poetry run python manage.py dumpdata > "$DUMP_FILE"

  echo -e "🧹 Stopping and removing containers..."
  docker-compose down

  echo -e "${GREEN}✅ Done.${NC}"
  exit 0
}
trap cleanup SIGINT

# Full reload: reset everything
if [ "$RELOAD" = true ]; then
  echo -e "${YELLOW}🔄 --reload flag detected: performing full setup...${NC}"
  docker-compose down

  echo -e "${YELLOW}🚀 Starting containers...${NC}"
  docker-compose up --build -d

  echo -e "${YELLOW}⏳ Waiting for services to be ready...${NC}"
  sleep 5  # ensure DB is really ready — optional, since healthcheck exists

  echo -e "${YELLOW}📂 Applying migrations...${NC}"
  docker-compose exec web poetry run python manage.py migrate

  if [ -f "$DUMP_FILE" ]; then
    echo -e "${YELLOW}📥 Loading data from ${DUMP_FILE}...${NC}"
    docker-compose exec web poetry run python manage.py loaddata "$DUMP_FILE"
  else
    echo -e "${RED}⚠️  No ${DUMP_FILE} found — skipping loaddata.${NC}"
  fi

  docker exec -i bracket_db_1 psql -U admin -d bracketDB < ./core/sql/calc_aggregations.sql
else
  echo -e "${YELLOW}📦 Skipping migrations and loaddata (no --reload). Starting containers...${NC}"
  docker-compose up -d
  sleep 5
fi

echo -e "${GREEN}Setup complete!${NC}"
echo -e "Access your application at:"
echo -e "  - Django: ${YELLOW}http://localhost:8000${NC}"
echo -e "  - Admin: ${YELLOW}http://localhost:8000/admin${NC}"
echo -e "  - Flower: ${YELLOW}http://localhost:5555${NC}"


# Start Django server (logs stream for visibility)
echo -e "${GREEN}🚀 Django server running — press Ctrl+C to dump data and stop containers.${NC}"
docker-compose logs -f web
