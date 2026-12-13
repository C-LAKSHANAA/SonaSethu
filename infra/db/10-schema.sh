#!/bin/sh
# Runs once, when the postgres volume is first created (docker-entrypoint-initdb.d).
# Loads contracts/schema.sql (owner: A). Safe whether the entrypoint executes or sources it.
#
# SCHEMA_STRICT=1 (CI): any error stops the database from starting.
# SCHEMA_STRICT=0 (local default): if the strict load fails, it loads what it can, prints every
#   error, and carries on, so the rest of the stack can still start. See
#   docs/contract-requests/D-004.md for the known errors and their fix.

sonasetu_psql() { psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -q "$@"; }

echo "SonaSetu: loading contracts/schema.sql"
if sonasetu_psql -v ON_ERROR_STOP=1 --single-transaction -f /sonasetu/schema.sql; then
    echo "SonaSetu: schema loaded with no errors"
elif [ "${SCHEMA_STRICT:-0}" = "1" ]; then
    echo "SonaSetu: schema has errors and SCHEMA_STRICT=1, stopping" >&2
    exit 1
else
    echo "################################################################################" >&2
    echo "SonaSetu WARNING: contracts/schema.sql has errors (see D-004). Loading what loads;" >&2
    echo "the statements listed below did NOT run. Do not use this database for real records." >&2
    echo "################################################################################" >&2
    sonasetu_psql -v ON_ERROR_STOP=0 -f /sonasetu/schema.sql 2>&1 | grep -E "ERROR|LINE" >&2 || true
fi

tables=$(sonasetu_psql -At -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
echo "SonaSetu: $tables tables in the database"
if [ "$tables" -lt 19 ]; then
    echo "SonaSetu: expected at least 19 tables from schema.sql, stopping" >&2
    exit 1
fi
