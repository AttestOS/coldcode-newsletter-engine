-- No public route or Pages binding. This DB must be restricted to authorized operators.
CREATE TABLE IF NOT EXISTS contact_snapshot (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  refreshed_at TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  counts_json TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status = 'provisional_not_authorized_for_sending')
);
