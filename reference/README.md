# Reference integrations

**Reference to read, not a supported module.** Each folder is what the Claude Code skill
`tribunedesk-integration` built on a sample project (levels 1 and 2, webhook mode), reviewed by a
person and kept as an example. Use them to see what a finished integration looks like; build your
own with the skill, against your CMS and the current contract.

| Folder | CMS | Built in run | Checked on contract |
|---|---|---|---|
| `django/` | a small Django 5.2 blog (the whole project) | `django-l12`, 2026-11-12 | 3.9.0-draft |
| `drupal/` | Drupal 11: the custom module, settings and Composer lines | `drupal-l12`, 2026-11-12 | 3.9.0-draft |
| `strapi/` | Strapi 5, levels 1-4: a pointer to the official plugin `strapi-plugin-tribunedesk` at a pinned tag, and its manifest | built with the skill 1.8.2, 2026-11-28 | 3.9.0-draft |

Both were built on contract 3.4.1-draft and changed since by hand for 3.5 (the embed filter), 3.7 (the publication mode) and
3.9 (the body filter on a parser); each folder's `REFERENCE.md` lists the changes. "Checked on contract"
is the one its `REFERENCE.md` check command and its `tribunedesk.json` name; a test keeps the
three equal and on a contract the current `tdkit` supports.

CI checks Django and Drupal with `tdkit check --levels 1,2 --mode webhook`, and Strapi with levels
1-4, on every pull request that changes `reference/`, `src/tdkit/` or `plugins/` (jobs
`reference-django`, `reference-drupal` and `reference-strapi`), on the contract of `ci/contract-tag`.
The Strapi reference is the official plugin's own repository at the tag in `strapi/plugin-tag`, not
a copy (`strapi/REFERENCE.md`).

What a reviewer changed after the run, and why, is listed in each folder's `REFERENCE.md`.
