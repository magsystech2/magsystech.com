CREATE TABLE ideas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  app TEXT NOT NULL CHECK (app IN ('linecut', 'trendframe')),
  title TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'open', 'planned', 'done', 'hidden')),
  made TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX ideas_status ON ideas (app, status);
CREATE TABLE votes (
  post INTEGER NOT NULL REFERENCES ideas (id) ON DELETE CASCADE,
  voter TEXT NOT NULL,
  PRIMARY KEY (post, voter)
) WITHOUT ROWID;
