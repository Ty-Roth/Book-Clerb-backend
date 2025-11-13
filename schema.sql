-- SQLite schema
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT
);

CREATE TABLE polls (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  is_open INTEGER DEFAULT 1,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE poll_books (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  poll_id INTEGER NOT NULL,
  title TEXT,
  authors TEXT,
  isbn TEXT,
  thumbnail TEXT,
  avg_rating REAL,
  source TEXT,
  FOREIGN KEY(poll_id) REFERENCES polls(id)
);

CREATE TABLE votes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  poll_id INTEGER NOT NULL,
  voter_name TEXT,
  book1 INTEGER,
  book2 INTEGER,
  book3 INTEGER,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY(poll_id) REFERENCES polls(id),
  FOREIGN KEY(book1) REFERENCES poll_books(id),
  FOREIGN KEY(book2) REFERENCES poll_books(id),
  FOREIGN KEY(book3) REFERENCES poll_books(id)
);
