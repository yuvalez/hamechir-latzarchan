-- One row per finished game. `game` is a random id made for that one game, so days cannot be linked to a person.
CREATE TABLE scores (day TEXT NOT NULL, game TEXT NOT NULL, score INTEGER NOT NULL, PRIMARY KEY (day, game)) WITHOUT ROWID;
-- Games per score, so a comparison reads at most one row per possible score however many people play.
CREATE TABLE tally (day TEXT NOT NULL, score INTEGER NOT NULL, n INTEGER NOT NULL, PRIMARY KEY (day, score)) WITHOUT ROWID;
CREATE TRIGGER count_score AFTER INSERT ON scores BEGIN
  INSERT INTO tally VALUES (NEW.day, NEW.score, 1) ON CONFLICT (day, score) DO UPDATE SET n = n + 1;
END;
