CREATE TABLE IF NOT EXISTS agent_workflows (
   id TEXT PRIMARY KEY, agent TEXT NOT NULL REFERENCES principals(id),
   driver TEXT NOT NULL, model TEXT, completed INTEGER NOT NULL CHECK (completed IN (0,1)),
   status TEXT NOT NULL, created BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS agent_workflows_recent ON agent_workflows(agent, created);
