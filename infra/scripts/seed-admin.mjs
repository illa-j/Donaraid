#!/usr/bin/env node
/**
 * Create or promote a local development owner admin inside the compose API
 * container. The backend intentionally has no public bootstrap endpoint, so
 * this uses the app's own models and password hasher against the compose DB.
 *
 * Usage:
 *   node infra/scripts/seed-admin.mjs
 *   node infra/scripts/seed-admin.mjs --username admin --password Admin12345
 */
import { existsSync } from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, "../..");

function arg(name, fallback) {
  const index = process.argv.indexOf(`--${name}`);
  if (index !== -1 && process.argv[index + 1]) {
    return process.argv[index + 1];
  }
  return process.env[`DEV_ADMIN_${name.toUpperCase()}`] || fallback;
}

const username = arg("username", "admin");
const password = arg("password", "Admin12345");
const envFile = path.join(ROOT, "backend/.env");
const composeArgs = [
  "compose",
  "-f",
  "infra/docker-compose.base.yml",
  "-f",
  "infra/docker-compose.dev.yml",
];
if (existsSync(envFile)) {
  composeArgs.push("--env-file", envFile);
}

const code = `
import asyncio, sys
from sqlalchemy import select
from adapters.database.database_session import session_scope
from adapters.database.models.admin import AdminModel

async def main():
    username, password = sys.argv[1], sys.argv[2]
    async with session_scope() as session:
        existing = await session.scalar(
            select(AdminModel).where(AdminModel.username == username)
        )
        if existing:
            existing.is_owner = True
            print(f"Admin '{username}' already exists; ensured owner role.")
            return
        session.add(AdminModel.create(username=username, raw_password=password, is_owner=True))
        print(f"Created owner admin '{username}'.")

asyncio.run(main())
`;

const result = spawnSync(
  "docker",
  [
    ...composeArgs,
    "exec",
    "-T",
    "api",
    "/app/.venv/bin/python",
    "-c",
    code,
    username,
    password,
  ],
  { cwd: ROOT, stdio: "inherit" },
);

if (result.status !== 0) {
  console.error("Could not seed admin: is the compose stack running?");
  process.exit(result.status ?? 1);
}
