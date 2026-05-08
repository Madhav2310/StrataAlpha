#!/bin/bash

# =============================================================================

# StrataAlpha Database Setup

# =============================================================================

# Creates the PostgreSQL database, user, extensions, and runs migrations.

# Prerequisites: PostgreSQL must be running locally (e.g., via Homebrew).

# =============================================================================



set -e



DB_NAME="strataalpha"

DB_USER="strataalpha_user"

DB_PASSWORD="strataalpha_dev_password"

DB_HOST="localhost"

DB_PORT="5432"



echo "=== StrataAlpha Database Setup ==="



# Step 1: Create user if not exists

echo "[1/5] Creating database user..."

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -tc "SELECT 1 FROM pg_roles WHERE rolname='$DB_USER'" \

  | grep -q 1 \

  || psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -c "CREATE USER $DB_USER WITH PASSWORD '$DB_PASSWORD' CREATEDB;"

echo "  User '$DB_USER' ready."



# Step 2: Create database if not exists

echo "[2/5] Creating database..."

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -tc "SELECT 1 FROM pg_database WHERE datname='$DB_NAME'" \

  | grep -q 1 \

  || psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -c "CREATE DATABASE $DB_NAME OWNER $DB_USER;"

echo "  Database '$DB_NAME' ready."



# Step 3: Install extensions

echo "[3/5] Installing PostgreSQL extensions..."

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" <<SQL

  CREATE EXTENSION IF NOT EXISTS vector;

  CREATE EXTENSION IF NOT EXISTS pg_trgm;

  CREATE EXTENSION IF NOT EXISTS unaccent;

  CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

SQL

echo "  Extensions (vector, pg_trgm, unaccent, uuid-ossp) installed."



# Step 4: Grant privileges

echo "[4/5] Granting privileges..."

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c "GRANT ALL PRIVILEGES ON DATABASE $DB_NAME TO $DB_USER;"

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c "GRANT ALL ON SCHEMA public TO $DB_USER;"

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO $DB_USER;"

psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c "ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO $DB_USER;"

echo "  Privileges granted."



# Step 5: Run Alembic migrations

echo "[5/5] Running migrations..."

cd "$(dirname "$0")/.."

alembic upgrade head

echo "  Migrations complete."



echo ""

echo "=== Database setup complete! ==="

echo "Connection: postgresql+psycopg://$DB_USER:****@$DB_HOST:$DB_PORT/$DB_NAME"

echo ""

echo "Next steps:"

echo "  1. Start the API:    make run-api"

echo "  2. Run ingestion:    python scripts/parallel_ingest.py --count 50 --max-filings 3"

echo "  3. Start frontend:   make run-web"




Comments

timepassmadhav7 May 2026 at 09:43
initially i was using gpt 5.4 smth api. recently i moved to 4o mini. has the perfomance degraded? look at the notes i left, it did not take "abhi sir" as an entity. investigate and let me know, shall we strenthne the sythem propt or what can we do? claude code told me that for this task the api change wouldn't cause much of a performance difference
21:56



Worked for 11m 12s
I dug through the entity tagging path. Short version: I would not treat this as “just strengthen the system prompt.” The prompt does need improvement, but the pipeline has a few structural issues that will keep causing confusing misses or stale entities.

What Happened With “Abhi Sir”
The current extractor prompt in
api/services/entity_extractor.py (line 38)
defines person entities as “Named individuals with proper names” and examples only full names like “Sarah Chen.” That biases gpt-4o-mini away from informal Indian-style notes like Abhi sir, Rao sir, Dr Mehta, or first-name-only references.

So yes, moving from a stronger model to gpt-4o-mini may make this kind of edge case worse. But Claude Code is also partly right: for clean structured extraction, 4o-mini should be fine. The real issue is that our task definition is under-specified for your actual note style.

Issues That Stand Out

Prompt is too narrow for people
It asks for “proper names,” which can exclude exactly the kind of real-world person reference you wrote: Abhi sir.

Personal-tag skip can suppress useful people
In
api/routers/sessions.py (line 735)
, if tags are exactly ["personal"], entity extraction is skipped entirely. A note like “Talk to Abhi sir” could easily be classified as personal/admin, meaning no entity extraction runs at all.

Entity extraction is not idempotent
Re-running extraction for the same observation creates another EntityMention and increments mention_count again in
api/services/entity_extractor.py (line 254)
. That means a reprocess/backfill can inflate counts and conviction signals.

Edits do not re-extract
Editing an observation updates the text, but does not clear/rebuild entities. So if a note is corrected later, the knowledge panel can stay stale.

Deletes do not repair entity counts
Deleting an observation cascades the mention rows, but Entity.mention_count is not decremented/rebuilt. Over time, the entity panel can drift.

Deduping is too naive
Canonical name is just lowercase. So Abhi sir, Abhi, Dr Abhi, and Abhi Sir can become fragmented or inconsistent.

No regression/eval harness
There is currently no small test set saying: this note should produce these entities. Without that, changing models or prompts is guesswork.

My Recommendation
Do not add a regex band-aid. The clean fix is:

Update the extraction prompt with explicit examples for informal but real person references: Abhi sir, Dr Rao, Anita from Sequoia, met Raj.
Add a small entity extraction eval set before changing behavior.
Add an observation reprocess flow that clears old mentions for that observation, re-extracts, and recomputes counts safely.
Add a uniqueness guard for (entity_id, observation_id) so repeated extraction cannot double-count.
Stop skipping all ["personal"] notes blindly; instead extract people, but avoid generating convictions from personal/admin notes.
Add a configurable ENTITY_EXTRACTION_MODEL, so we can keep briefs on gpt-4o-mini but switch extraction to a stronger model later without touching code.
So: the current entity tagging is a decent MVP, but not yet rigorous enough. For your use case, I’d improve the system prompt plus the pipeline correctness. Strengthening only the prompt would be better, but still fragile.

