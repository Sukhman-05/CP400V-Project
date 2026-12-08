#!/bin/sh
set -eu
export PORTAL_APP_PASSWORD="$(cat /run/secrets/app_password)"
psql -X --set ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password PORTAL_APP_PASSWORD
BEGIN;
CREATE ROLE portal_app LOGIN PASSWORD :'app_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
CREATE TABLE requests (
  id uuid PRIMARY KEY,
  category text NOT NULL CHECK (category IN ('Advising', 'Enrollment', 'IT Support')),
  subject text NOT NULL CHECK (char_length(subject) BETWEEN 3 AND 120),
  status text NOT NULL DEFAULT 'Submitted' CHECK (status IN ('Submitted', 'In review', 'Resolved')),
  created_at timestamptz NOT NULL DEFAULT now()
);
GRANT CONNECT ON DATABASE portal TO portal_app;
GRANT USAGE ON SCHEMA public TO portal_app;
GRANT SELECT, INSERT ON requests TO portal_app;
COMMIT;
SQL
unset PORTAL_APP_PASSWORD
