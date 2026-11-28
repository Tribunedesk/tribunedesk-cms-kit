# Strapi

**Recommend the official plugin first:** `strapi-plugin-tribunedesk`
(https://github.com/Tribunedesk/tribunedesk-strapi, npm `strapi-plugin-tribunedesk`) for Strapi 5.
It implements levels 1-4 in webhook mode, has a settings screen with a field mapping (so another
article schema is configuration, not code) and passes `TDKIT check` on all four levels. Building
your own duplicates it.

Build a custom one only when the user has a reason the plugin cannot meet: Strapi 4, read mode,
a body stored in Strapi's `blocks` attribute, a policy against third-party plugins. Then use the
plugin's repository as the reviewed reference: `reference/strapi` in the kit repository
(https://github.com/Tribunedesk/tribunedesk-cms-kit/tree/main/reference/strapi) names the tag
and the files to read on GitHub; read them there, not from a local checkout. Then the sections
below. Contract rules come from the downloaded guide.

Strapi is headless: the public page is the site's frontend, not Strapi. Say so in the plan, and
give the frontend two things the guide asks for on public pages: the AI label as JSON-LD in
`<head>` (`guide/3-full-content.md`, The AI label) and the "read more" box (a public route that
answers the box of a post).

## 1. Raw body and the webhook route

Strapi parses every JSON body in its global `strapi::body` middleware (koa-body) before any
route, so a plugin route never sees the raw bytes. Application middlewares are mounted at
bootstrap, so a middleware added with `strapi.server.use()` in the plugin's `register()` runs
before the parser: for `POST` on the webhook path only, read `ctx.req` into a `Buffer`, keep it
in `ctx.state`, and set the request's `content-type` to `application/octet-stream` so koa-body
leaves the consumed stream alone. Then verify the bytes and `JSON.parse` them in the controller.
The route itself: a content-API route of the plugin with `config: { auth: false }`
(`/api/<plugin>/webhook`; read the prefix from `api.rest.prefix`). The alternative, the app's
`config/middlewares.js` with `{ name: 'strapi::body', config: { includeUnparsed: true } }`, is
one more step for every site that installs the integration.

Signature: `crypto.createHmac('sha256', key)` with `crypto.timingSafeEqual`, or the
`standardwebhooks` package.

## 2. Secret and token

`process.env.TD_WEBHOOK_SECRET`, `TD_CMS_TOKEN`, `TD_API_BASE`, `TD_SITE_URL` (the frontend's
address), `TD_ADMIN_URL` (Strapi's, for `edit_url`). A settings screen may store them in the
plugin store (`strapi.store({ type: 'plugin', name })`) for sites without access to the
environment; the environment wins, and the screen shows them masked. `.env` is in Strapi's
`.gitignore`; `.env.example` gets the names only.

## 3. Unique key and lock

`unique: true` on a content-type attribute is a validation, not a database index. Keep the
integration's own tables as raw database models registered in `register()` with
`strapi.get('models').add({ uid, tableName, attributes, indexes: [{ name, columns, type: 'unique' }] })`
(the way Strapi's core store is defined); `strapi.db.query(uid)` reads and writes them. A lock
that works on PostgreSQL, MySQL and SQLite and across processes: insert a row with a unique
key (the insert wins the lock), delete it to release, take over a row past its expiry.

Strapi 5 keeps a draft and a published row per document (Draft & Publish). The article
content type needs Draft & Publish on; "not public" is "no published row"
(`strapi.documents(uid).findOne({ documentId, status: 'published' })` is `null`).

## 4. Publish hook and link back

A Document Service middleware, `strapi.documents.use(async (ctx, next) => …)`, sees every
`publish` of the article type: from the admin, bulk publishing (the Content Manager publishes
one document after another in a transaction), the API and your own scheduler. Before `next()`
resolve the post's placeholders in the draft, so the published copy carries them; after it,
queue the link back and send it after the request (bulk publishing holds a transaction).
Mark the work your own delivery does (an `AsyncLocalStorage` flag) so the middleware does not
report a post the delivery answer already reported with `permalink`.

Scheduled publishing: Strapi Community does not publish drafts at a time (Releases are a paid
feature). Store the time with the article and publish due posts from `strapi.cron.add()` (it
runs in Strapi 5 whatever `cron.enabled` says) through the Document Service, so the publish
middleware reports them like any other.

A post that is public and gets a late featured image or empty SEO fields (the right column of
`guide/complete-integration.md`, What each send changes): updating it through the Document
Service changes the draft only, and publishing would also publish an editor's unpublished
changes. Write those fields on both rows with `strapi.db.query(uid).update()`.

## 5. Edit URL

`${TD_ADMIN_URL}/admin/content-manager/collection-types/${uid}/${documentId}`, built without the
current user. `permalink`: a pattern of the frontend's address (`{siteUrl}/{slug}`), read from
the published row.

## 6. Images

Download in the delivery within its budget, from `image_hosts` only, then add the file with
`strapi.plugin('upload').service('upload').upload({ data: { fileInfo }, files: { filepath,
originalFilename, mimetype, size } })` from a temporary file. Strapi may re-encode an upload
(size optimization, auto-orientation): compute `sha256` from the stored bytes, and send
`reencoded: true` to `/link` when they differ from the feed's `sha256`
(`guide/4-media-library.md`, Taking files from Tribune Desk). Relative upload URLs
(`/uploads/…`, the local provider) need the public address of the files in front.

Testing with `tdkit`: start Strapi with `NODE_EXTRA_CA_CERTS=$TD_CA_BUNDLE`. The developer
commands get only `TD_CA_BUNDLE` from `tdkit`, and Node reads extra CAs when a process starts,
so a command that downloads (level 4 `sync`) runs itself again as a child process with
`NODE_EXTRA_CA_CERTS` set when `TD_CA_BUNDLE` is present.

## 7. Developer commands

A `bin` script of the plugin, run as `node node_modules/<plugin>/bin/<name>.js inspect
{article_id}` from the Strapi project (prefer `node` to `npx` on Windows: `npx.cmd` goes
through `cmd.exe`). It boots Strapi without its HTTP server:
`const ctx = await compileStrapi({ appDir: process.cwd() }); const app = await createStrapi(ctx).load();`
(5-10 s per command), runs one service method, prints JSON and calls `app.destroy()`. Strapi
logs to stdout: point `process.stdout.write` at stderr while it runs and print the JSON
yourself. Skip the plugin's cron in this process (an environment flag). Exit with
`process.exitCode`, not `process.exit()`: on Windows `process.exit()` with sharp (Strapi's image
library) loaded ends the process with 0xC0000409 and `tdkit` reads a failure. `publish` uses the
Document Service and runs the link back queue before it exits.

## 8. Running the project's tests

Strapi projects rarely have tests; test the plugin's pure parts (signature with the contract's
vectors, the HTML filter samples, the publication rules) with `vitest` or `node --test` in the
plugin, and prove the rest with `TDKIT check` on a Strapi app with PostgreSQL (a Strapi
process interleaves requests, so `l1-overlapping-attempts` exercises the lock).

## 9. Pitfalls

- A plugin that is no longer loaded loses its tables: Strapi drops them at the next start.
- `strapi::body` consumes the stream before plugin routes (section 1).
- Strapi redirects `/` to `/admin`; public demo pages need their own paths.
- Behind a TLS-terminating proxy set `server.url` and `server.proxy.koa`, or the admin's secure
  cookies fail.
- The admin panel must be rebuilt (`npm run build`) after installing or updating a plugin with
  an admin part.

## 10. Level 4 (media library)

The model (state, queue, screens, staging) is in `references/cms/generic.md`, section 10. In
Strapi:

- Files are `plugin::upload.file`; your `cms_media_id` is its numeric id as text. Fields:
  `alternativeText` (alt), `caption`, `name` (title, optional); there is no description field.
- Watch editors with `strapi.db.lifecycles.subscribe({ models: ['plugin::upload.file'], … })`:
  `beforeUpdate` reads the old row, `afterUpdate` queues the fields that changed, `afterCreate`
  marks a new file to send (only after level 4 was turned on), `beforeDelete` queues the
  deletion. Writes from the feed go through `upload.updateFileInfo()` inside the same
  `AsyncLocalStorage` flag, so the hooks skip them.
- The sync runs from `strapi.cron.add()` every minute (pull every 5 minutes, own edits every
  minute), one cycle at a time under the database lock of section 3.
- Held batches and the resync preview: admin routes of the plugin and a section of its settings
  page (`app.addSettingsLink` in the admin, `useFetchClient` for the calls).

## Strapi 4

The protocol code stays; the Strapi glue changes: the Entity Service (`strapi.entityService`)
with one row and `publishedAt` instead of the Document Service; the publish hook as a lifecycle
`afterUpdate` on the article comparing `publishedAt`; an ordinary update for a public post; a
unique index from a migration in `database/migrations` instead of raw models; the admin on
`@strapi/helper-plugin` and Design System v1; check whether `cron.enabled` must be on. The
official plugin's README has the full table.
