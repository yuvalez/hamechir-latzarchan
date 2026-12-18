-- Daily totals of what players do. No rows per player or per visit.
CREATE TABLE events (day TEXT NOT NULL, name TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, name)) WITHOUT ROWID;
