# Bugout Brain website

[thebugoutbrain.com](https://thebugoutbrain.com) is published through ChatGPT Sites on Cloudflare. This directory imports the Sites v5 source at commit `4d0cc942eb68555bdc50a414e7bb7cc7744136d5` with revised copy in `worker/page.html`. Generated dist files are excluded. The existing Sites project ID and DB binding are in `.openai/hosting.json`. No credentials or production records belong here.

From this directory with Node 22.13+ and npm plus Python 3.11+ in a virtual environment, run

```sh
python3 -m pip install -r requirements.txt
npm ci
npm run build
npm run validate
node scripts/test.mjs
```

The build regenerates the four drawings and PDF from scripts/plates.py, bundles the interactive explorer and embeds the static assets in a Worker. Tests use in-memory SQLite. The waitlist handler is in worker/index.js and its schema is in drizzle/.

## Release

A GitHub merge alone does not publish this copy. Compare against the latest Sites source first and reconcile any edits since v5. Sync this directory to the existing Sites project root, preserving its D1 binding. Rebuild and validate, save a new Sites version and review privately. Obtain Beau’s explicit approval before publishing that version to the custom domain. Verify the public page and explorer without submitting real signup data. Record the published version and corresponding GitHub commit in the issue.
