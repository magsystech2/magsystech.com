CREATE TABLE ideas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  app TEXT NOT NULL,
  title TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'open', 'planned', 'done', 'hidden')),
  votes INTEGER NOT NULL DEFAULT 0,
  made TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ideas_status ON ideas (app, status);
CREATE TABLE votes (
  idea INTEGER NOT NULL REFERENCES ideas (id) ON DELETE CASCADE,
  voter TEXT NOT NULL,
  PRIMARY KEY (idea, voter)
) WITHOUT ROWID;
