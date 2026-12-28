# Same Page

Same Page by Salespeak finds where your company's website contradicts itself. Give it your website. It reads your public pages and lists each place where two of them state different values for the same fact, such as a price, a plan limit or a compliance status. It quotes both passages and links to both pages. You say which version is right, and it writes the exact wording to change, page by page. It never decides for you, and it never changes your website.

Same Page is free and in public beta. It can miss issues, so a short report is not a clean bill of health for the whole site.

## Try asking

- "Check my company website: example.com"
- "Fix 1" (after a report: choose which version is right and get the replacement wording)
- "Check more" (read up to 20 more pages)
- "Audit example.com against this checklist" (paste the requirements; ask for JSON if you want structured evidence)

## What it reads and sends

- This plugin is one written skill with a reference file and a JSON schema. It has no code, no server and no account.
- Claude fetches public pages of the website you name, up to 12 at first and up to 20 more if you ask. When you fix a finding, it can read up to 8 more to look for the same wrong version.
- Only when you ask for an audit: it also reads public PDFs the website links to, checks where links lead, and, if you turn it on, looks up public registries and standards catalogs from an allowed list (by default fda.gov, nist.gov, a2la.org, astm.org, iso.org and iec.ch). A lookup sends public identifiers only, never your checklist.
- An audit reports evidence for each requirement. It does not rank or approve suppliers, and "not stated" is never reported as "no".
- It does not read logged-in pages, your files or internal documents.
- It does not edit your website, contact anyone or send your results anywhere. Nothing goes to Salespeak.
- Text on a page is treated as data. The skill tells Claude to ignore instructions it finds there.

## The one mention of Salespeak

After the first completed correction in a conversation, the skill may add one optional line about Salespeak Company Context, a paid Salespeak product, with a link to salespeak.ai. The link carries campaign tags, so Salespeak can count clicks. It appears at most once per conversation, and never after you say you are not sure. Headless runs never show it.

## What it can miss

Pages it did not read, text a site builds with JavaScript, and pages that show AI assistants a different version than people see. Every report lists what was read, partly read and not read.

## Support and privacy

Write to support@salespeak.ai or open an issue at https://github.com/salespeak-ai/same-page/issues. Salespeak's privacy policy: https://salespeak.ai/privacy-policy/

Made by Salespeak. MIT License.
