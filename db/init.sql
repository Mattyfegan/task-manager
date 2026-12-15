CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    completed INTEGER NOT NULL DEFAULT 0
);

-- Seed rows are inserted only when the table is empty, so init_db() and
-- create_databse.py can be re-run without creating duplicates.
INSERT INTO tasks (title, description, completed)
SELECT * FROM (
    SELECT 'Learn SQL' AS title,
           'Learn the basics of SQL for database management.' AS description,
           0 AS completed
    UNION ALL SELECT 'Build a web app',
           'Create a simple web application using Flask.',
           0
    UNION ALL SELECT 'Write documentation',
           'Document the project for future reference.',
           0
)
WHERE NOT EXISTS (SELECT 1 FROM tasks);

UPDATE tasks
    SET completed = 1
    WHERE id = 1;
