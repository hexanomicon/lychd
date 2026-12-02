-- Documents the user has indexed, and their text chunks with embeddings.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id             bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    path           text        NOT NULL UNIQUE,          -- absolute path on the user's machine
    file_name      text        NOT NULL,
    kind           text        NOT NULL CHECK (kind IN ('pdf', 'docx')),
    sha256         text        NOT NULL,                 -- file content hash, to skip unchanged files
    page_count     int,                                  -- PDFs only
    skipped_pages  int[]       NOT NULL DEFAULT '{}',    -- pages with no extractable text (images)
    parser_version text        NOT NULL,
    embed_model    text        NOT NULL,                 -- re-embed when the embedding model changes
    ingested_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE chunks (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id bigint       NOT NULL REFERENCES documents (id) ON DELETE CASCADE,
    ord         int          NOT NULL,                   -- order within the document
    page        int,                                     -- 1-based PDF page; NULL for Word files
    locator     text         NOT NULL,                   -- human-readable place: 'p. 3' or 'section "Budget"'
    text        text         NOT NULL,
    embedding   vector(1024) NOT NULL,
    tsv         tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED,
    UNIQUE (document_id, ord)
);

CREATE INDEX chunks_tsv_idx ON chunks USING gin (tsv);
-- No vector index yet: an exact scan is fast at this size. Add HNSW when collections grow.
