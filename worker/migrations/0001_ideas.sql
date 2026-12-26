CREATE TABLE ideas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'open', 'planned', 'done', 'hidden')),
  made TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ideas_status ON ideas (status);
CREATE TABLE votes (
  post INTEGER NOT NULL REFERENCES ideas (id) ON DELETE CASCADE,
  voter TEXT NOT NULL,
  PRIMARY KEY (post, voter)
) WITHOUT ROWID;
