-- How each of the day's products was guessed: low, high, hit, or none when the time ran out. Totals only, no rows per player.
CREATE TABLE guesses (day TEXT NOT NULL, item INTEGER NOT NULL, kind TEXT NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, item, kind)) WITHOUT ROWID;
