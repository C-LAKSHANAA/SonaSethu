#!/bin/sh
# Loads seed/out/seed.sql (owner: D): parties, relationships and scales, the rows the API cannot
# create. Everything else is created through the API: python -m seed.load_via_api.
# All or nothing; SEED=0 skips it.

if [ "${SEED:-1}" = "0" ]; then
    echo "SonaSetu: SEED=0, no demo data loaded"
else
    echo "SonaSetu: loading demo data (seed/out/seed.sql)"
    psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -q -v ON_ERROR_STOP=1 \
        -f /sonasetu/seed.sql || exit 1
    echo "SonaSetu: demo data loaded ($(psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -At \
        -c 'SELECT count(*) FROM parties') parties)"
fi
