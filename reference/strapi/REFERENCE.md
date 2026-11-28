# Strapi reference integration (levels 1-4, webhook)

**The reference is a published plugin, not a copy.** Unlike `django/` and `drupal/`, the Strapi
reference lives in its own repository, because it is also the official integration for Strapi 5:
`strapi-plugin-tribunedesk`, https://github.com/Tribunedesk/tribunedesk-strapi (MIT, npm
`strapi-plugin-tribunedesk`). This folder pins the tag it was checked at (`plugin-tag`), keeps
its manifest (`tribunedesk.json`) and says where to look. Built with the skill
`tribunedesk-integration` 1.8.2 on 2026-11-28 (contract 3.9.0-draft, levels 1-4, webhook) on a
Strapi 5.64 app with PostgreSQL, and reviewed by a person.

## Where things are (in the plugin repository, at the tag in `plugin-tag`)

| Path | What it is |
|---|---|
| `server/src/register.ts` | the raw body kept before `strapi::body`; the raw models; the hooks |
| `server/src/lib/` | Strapi-free protocol code: the signature check, the HTML filter on `sanitize-html`, the publication rules |
| `server/src/models.ts` | the plugin's tables, raw database models with unique indexes |
| `server/src/services/delivery.ts` | one delivery, step by step (`guide/complete-integration.md`), the image retry |
| `server/src/services/lock.ts`, `jobs.ts` | the lock on a unique row; the job queue and its runner |
| `server/src/services/posts.ts` | the field mapping onto any content type; Draft & Publish rows |
| `server/src/services/hooks.ts` | the Document Service middleware on `publish`; scheduled publishing |
| `server/src/services/linkback.ts`, `content.ts`, `taxonomy.ts`, `authors.ts`, `images.ts` | levels 2 and 3 |
| `server/src/services/media.ts` | level 4: the sync cycle, lifecycles on `plugin::upload.file`, resync, held batches, backfill |
| `bin/tribunedesk.js` | the developer commands for `tdkit check` |
| `admin/src/pages/Settings.tsx` | the settings screen: mapping, toggles, held batches, resync, log |
| `demo/` | a Strapi 5 app with a standard news model and the plugin, for checks and the sandbox |
| `scripts/check.sh` | the `tdkit check` command line for levels 1-4 |

## Check it

Linux or macOS, PostgreSQL on `127.0.0.1:5432` (user, password and database `strapi`), Node 24
(the lockfiles come from npm 11), `uv`:

```
git clone --branch "$(cat reference/strapi/plugin-tag)" https://github.com/Tribunedesk/tribunedesk-strapi.git strapi
cd strapi
npm ci && npm run build && mkdir -p .pack && npm pack --pack-destination .pack
cd demo && npm ci && npm install --no-save ../.pack/strapi-plugin-tribunedesk-*.tgz
cp .env.example .env     # fill Strapi's keys and the database; the TD_ lines below
cd ..
TD_CA_BUNDLE=<the CA path tdkit mock prints> bash scripts/demo-server.sh &
TD_DOCS=<the path tdkit docs prints> bash scripts/check.sh 1,2,3,4
```

with, in `demo/.env`, the mock's public test values: `TD_API_BASE=http://127.0.0.1:8787`,
`TD_CMS_TOKEN=tdcms_mock`, `TD_WEBHOOK_SECRET=whsec_dGRraXQtbW9jay1zaWduaW5nLXNlY3JldC0wMDAwMDA=`,
`TD_SITE_URL=http://localhost:3000`, `TD_ADMIN_URL=http://localhost:1337`.

On Windows the same works from Git Bash; run the developer commands with `node`, not `npx`
(`npx.cmd` goes through `cmd.exe`), and expect 6-11 s per command (each boots Strapi), about 17
minutes for levels 1-4. CI does the same on Ubuntu (job `reference-strapi`), on the contract of
`ci/contract-tag`.

Last checked 2026-11-28 on Windows 11 (Strapi 5.64.0, PostgreSQL 16, Node 24): tdkit 1.8.2,
contract 3.9.0-draft, levels 1-4 with `--social-flag --taxonomy-sync-cmd --backfill
--body-images`: 39 passed, 0 failed, 3 skipped (read mode, not built). `tribunedesk.json` was
written from that run's report.

## Changed by the reviewer

Nothing was changed by hand after the run; what the run had to find out, because the skill had
no Strapi reference then, is now in the skill's `references/cms/strapi.md`: the raw body before
`strapi::body`, raw models for unique indexes, the Document Service middleware and the two rows
of Draft & Publish, `TD_CA_BUNDLE` for commands that download, `process.exitCode` on Windows,
the dropped tables of an unloaded plugin.
