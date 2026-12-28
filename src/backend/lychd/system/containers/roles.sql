-- Create the table owner, the runtime role and the pgvector extension in a new cluster. lychd-provision runs this as the
-- administrator, before PostgreSQL accepts network connections. Vessel's migrations grant the
-- runtime role its access to each table.

-- A failed statement would otherwise put a password in the log.
SET log_min_error_statement = panic;

\set owner_password `cat /run/secrets/lychd_db_owner_password`
\set runtime_password `cat /run/secrets/lychd_db_runtime_password`

CREATE ROLE lychd_owner LOGIN PASSWORD :'owner_password';
CREATE ROLE lychd_runtime LOGIN PASSWORD :'runtime_password';

ALTER DATABASE :"DBNAME" OWNER TO lychd_owner;
ALTER SCHEMA public OWNER TO lychd_owner;
-- PostgreSQL 14 and older let every role create tables here.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO lychd_runtime;

-- Only a superuser can create this extension, so a migration that runs as lychd_owner cannot add it.
CREATE EXTENSION vector;
