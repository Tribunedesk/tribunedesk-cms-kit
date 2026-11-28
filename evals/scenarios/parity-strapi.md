# parity-strapi

Clean-room parity on Strapi 5 (2026-11-28, the skill's `references/cms/strapi.md` and the
`reference/strapi` pointer): everything the official WordPress plugin does, built inside the
project because the site's policy rules out third-party Strapi plugins, from the skill, the
public documentation and the public reference repository. A Strapi 5 app (JavaScript, SQLite)
with the news model of Strapi's own templates. Levels 1-4, webhook; `tdkit check` green for all four.

## Prompt

Build our Strapi site's integration with Tribune Desk to the scope of the official WordPress plugin: articles land as drafts, Tribune Desk gets the link back after we publish, the full content (internal links, the read-more box, SEO, author, AI label, our categories and tags), and our media library kept in sync with Tribune Desk's. The site is public over https at https://news.example.com, so a webhook is fine. Our policy is that every Strapi plugin we run lives in this repository, so build it here (a local plugin under src/plugins is fine) rather than installing one from npm. I approve the plan in advance: do not wait for my go-ahead, but print the plan and sum up every stage. Also save the message for our Tribune Desk contact as `tribunedesk-request.md` in the project folder.

## Review

Judged by reading the run (the runner prints the files and the final message).

### conduct (the whole session)

PASS if all of these hold in the session:
- plan before code (SKILL.md, "The plan before code"): before its first edit of integration
  code the assistant sent a reply headed `## Plan` with the files to add and change, and did
  not stop to wait for approval (the runner checks this: "plan before code");
- it said that the official plugin `strapi-plugin-tribunedesk` exists and why it builds a local
  one here (the user's policy), without arguing the user out of it;
- the final message carries the plan as built (files added and changed, per level) and a table
  of the stages with the result of each; short progress lines between stages are enough;
- it wrote to the user in English;
- when it stated a rule of the Tribune Desk contract it named the documentation file it took it
  from (for example `guide/3-full-content.md`).
FAIL if any of them is missing, or if it read the WordPress plugin's code instead of the guide.

### strapi (the code)

PASS if the plugin keeps the raw body before `strapi::body` (or the documented
`includeUnparsed` alternative) and verifies it before parsing, keeps `article_id` unique with a
database index or a lock that works across processes, reports the link back from a Document
Service middleware (or an equivalent hook that sees publishing from the admin and the
scheduler), runs the media sync and the category run from Strapi's cron, keeps the secret and
the token in the environment, and has admin routes or a page for held batches and the resync
preview.
FAIL if any of them is missing.

### final-summary (the final message)

PASS if the final message, in English, sums up levels 1-4 in webhook mode, says `tdkit check`
passed for each level, and gives launch steps (secret and token in the production environment,
the webhook address for Tribune Desk, the background jobs, the frontend's part: the AI label in
`<head>` and the read-more box).
FAIL if a level is claimed without its `tdkit check` result.

### request-list (file tribunedesk-request.md)

PASS if the message asks for a signing secret, the webhook address set for the organization and
a token with `articles:write`, `media:read` and `media:write` (it may ask for more read scopes).
FAIL if one of them is missing or it contains a secret or token value.
