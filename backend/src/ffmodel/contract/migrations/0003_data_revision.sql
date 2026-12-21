-- A single generation shared by readers and loaders across processes.
CREATE TABLE data_revision (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    revision INTEGER NOT NULL
);
INSERT INTO data_revision (singleton, revision) VALUES (1, 0);
