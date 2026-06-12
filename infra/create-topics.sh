#!/usr/bin/env bash
# Create Origin's Kafka topics with 7-day retention.
# Usage: bash infra/create-topics.sh   (run after `make up`)
set -euo pipefail

KAFKA_CONTAINER="${KAFKA_CONTAINER:-origin-kafka-1}"
BOOTSTRAP="${KAFKA_BOOTSTRAP:-kafka:29092}"
RETENTION_MS=$((7 * 24 * 60 * 60 * 1000))   # 7 days

TOPICS=(
  "sprint.events"
  "ticket.events"
  "file.ingestion.events"
  "agent.events"
)

echo "Creating topics on ${KAFKA_CONTAINER} (${BOOTSTRAP})..."
for topic in "${TOPICS[@]}"; do
  docker exec "${KAFKA_CONTAINER}" kafka-topics \
    --bootstrap-server "${BOOTSTRAP}" \
    --create --if-not-exists \
    --topic "${topic}" \
    --partitions 3 \
    --replication-factor 1 \
    --config "retention.ms=${RETENTION_MS}"
  echo "  ✓ ${topic}"
done

echo
echo "Current topics:"
docker exec "${KAFKA_CONTAINER}" kafka-topics --bootstrap-server "${BOOTSTRAP}" --list
