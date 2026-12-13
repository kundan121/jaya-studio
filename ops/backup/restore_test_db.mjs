// Restore test, database half (JAY-4, 7 Dec 2026). Called by restore_test.ps1; not meant to be run alone.
// Loads one Paperclip SQL dump into a THROWAWAY Postgres (started by restore_test.ps1 in a new empty folder)
// with Paperclip's own restore code, then prints what came back as JSON on stdout.
//   node restore_test_db.mjs <port> <dump.sql.gz> <path to @paperclipai\db\dist\backup-lib.js>
// It never connects to the live Paperclip database.
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";
import { createHash } from "node:crypto";

const [port, dumpFile, backupLib] = process.argv.slice(2);
if (!port || !dumpFile || !backupLib) { console.error("usage: <port> <dump> <backup-lib.js>"); process.exit(64); }
if (port === "54329") { console.error("refusing: 54329 is the live Paperclip database port"); process.exit(64); }

const { runDatabaseRestore } = await import(pathToFileURL(backupLib).href);
const pgMod = await import(pathToFileURL(createRequire(backupLib).resolve("postgres")).href);
const postgres = pgMod.default ?? pgMod;

const base = `postgres://restoretest@127.0.0.1:${port}`;
const admin = postgres(`${base}/postgres`, { max: 1 });
await admin.unsafe("CREATE DATABASE paperclip_restore_test");
await admin.end();

const t0 = Date.now();
await runDatabaseRestore({ connectionString: `${base}/paperclip_restore_test`, backupFile: dumpFile });
const seconds = (Date.now() - t0) / 1000;

const sql = postgres(`${base}/paperclip_restore_test`, { max: 1 });
const one = async (q) => Number((await sql.unsafe(q))[0].n);
const counts = {
  tables: await one("select count(*) n from information_schema.tables where table_schema='public'"),
  companies: await one("select count(*) n from companies"),
  agents: await one("select count(*) n from agents"),
  issues: await one("select count(*) n from issues"),
  comments: await one("select count(*) n from issue_comments where deleted_at is null"),
  documents: await one("select count(*) n from documents"),
  document_revisions: await one("select count(*) n from document_revisions"),
};
const docs = (await sql.unsafe(
  `select i.identifier, d2.key, d.latest_body body, d.latest_revision_number rev, d.updated_at
     from issue_documents d2 join issues i on i.id = d2.issue_id join documents d on d.id = d2.document_id
    order by i.identifier, d2.key`)).map((r) => ({
  issue: r.identifier, key: r.key, rev: r.rev, updated_at: new Date(r.updated_at).toISOString(),
  sha256: createHash("sha256").update(r.body, "utf8").digest("hex"),
}));
const issues = (await sql.unsafe(
  `select identifier, (select count(*) from issue_comments c where c.issue_id = i.id and c.deleted_at is null) n
     from issues i order by identifier`)).map((r) => ({ issue: r.identifier, comments: Number(r.n) }));
await sql.end();
process.stdout.write(JSON.stringify({ seconds, counts, docs, issues }));
