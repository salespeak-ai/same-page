# Same Page

Same Page by Salespeak finds where your company's website contradicts itself. Give it your website. It reads your public pages, shows where two of them disagree (both passages quoted word for word, both linked), asks which version is right, and writes the exact wording to change.

It runs inside the AI assistant you already use: Claude, Grok, or any agent that can load a skill and fetch web pages.

**Public beta.** Same Page checks the public pages it can access. It can miss issues, and it never changes your website.

## Try it

| Where | How |
|---|---|
| Grok | Open the [Same Page bot](https://x.ai/bot/BrDgZVp_v3jBEUK7JMzvm), choose **Add to Grok Bot**, and type your website. |
| Claude (claude.ai) | Download [`same-page-claude-skill.zip`](claude/same-page-claude-skill.zip), then in Claude open **Customize > Skills**, choose **Add > Upload skill**, and upload the zip. Start a new chat: "Check my company website: example.com". Claude loads the skill on its own. |
| Claude Code | `/plugin marketplace add salespeak-ai/same-page`, then `/plugin install same-page@same-page`. |
| Skills CLI | With Node.js 22.20 or later, run `npx skills add salespeak-ai/same-page --skill same-page`, then start a new agent session and ask it to check your website. |
| Any other agent | Load [`same-page.md`](same-page.md) as the agent's instructions. The agent needs a tool that fetches a URL and returns the page text. |

Same Page no longer runs in ChatGPT: OpenAI retired custom GPTs on December 11, 2026.

## What it does

1. **Check.** Reads up to 12 pages first: pricing, terms, security and trust center, integrations, product pages, about. Reports within about a minute.
2. **Quote.** Every finding has two exact quotes and two links. A quote that is not in the fetched page text is dropped.
3. **Fix.** Say "fix 1". It shows both passages and asks: A is correct, B is correct, neither, or not sure. It waits for your answer and never picks for you.
4. **Correct.** After you answer, it searches the other pages for the same wrong version and lists every place it found, with the exact current text and the replacement, ready to paste into a ticket. It says how many pages it checked; pages it did not check may hold more.
5. **Not sure.** It writes a short request you can forward to whoever owns the answer, with both quotes and links. No replacement copy.

## Supplier audits and JSON evidence (optional)

Give only a website and nothing here applies. Add options and Same Page can also:

- **Audit against a checklist.** Each requirement, for each facility you name, comes back as verified, contradicted, missing or unverified, or ambiguous, with quotes and the pages checked. "Not stated" is never reported as "no".
- **Export JSON.** `format: json` or `dual`, in a published schema: [`evidence-v1.schema.json`](skills/same-page/schemas/evidence-v1.schema.json).
- **Check public registries and standards catalogs.** Off by default, read-only, and limited to an allowed list.
- **Check links** whose label names one facility or certificate and whose destination is another.
- **Read public PDFs** such as certificates and datasheets that the site links to.
- **Run headless.** One JSON document, no questions, no promotion, no saved state.

```text
Audit https://lab.example with these options:
{"format": "dual",
 "checklist": {"checklist_id": "labs", "requirements": [
   {"requirement_id": "R1", "priority": "mandatory", "targets": ["North Lab"],
    "description": "Facility holds active FDA ASCA accreditation.",
    "requires_external_verification": true}]},
 "discovery": {"profile": "testing_laboratory"},
 "external_verification": {"enabled": true}}
```

Checklists can also be YAML or a Markdown list. All options and rules: [`references/audit.md`](skills/same-page/references/audit.md).

| Limit | Default (callers can lower it) |
|---|---|
| Pages | 12, plus 20 with `include_second_pass` |
| Checklist | 50 requirements, 100 requirement and target pairs |
| Registry requests | 10, 15 seconds each |
| Link destinations | 10 |
| PDFs | 5 files, 10 MiB and 20 pages each, 60 pages in all |

Allowed registries when you turn checks on and give no list: fda.gov (FDA ASCA), nist.gov (NVLAP), a2la.org, astm.org, iso.org, iec.ch, and their subdomains. Your own `allowlist` replaces this one.

**What each assistant can do.** Same Page is instructions, so it can only do what the assistant's tools allow. Some fetch tools do not show HTTP status, link destinations or PDF text; the report then says so instead of guessing. Headless mode needs an assistant that can run without saved memory. If it cannot, Same Page refuses the run. Turn memory off in the assistant itself for automated runs: Same Page cannot stop an assistant that opens its memory before it loads the skill. The Grok bot loads its memory on its own, so expect it to refuse. The audit options were tested in Claude Code with saved test pages, not on Grok or claude.ai.

Same Page does not rank, shortlist or approve suppliers.

## What it does not do

- It does not edit your website, contact anyone, or send anything anywhere.
- It does not decide which version is true. Your answer is treated as your proposal, not a verified fact.
- It does not read logged-in pages, your files, or internal documents. By default it reads only the website you name. It reads public PDFs and public registries only in an audit.
- It can miss issues: pages it did not read, text a site builds with JavaScript (trust centers often do), and pages that show AI assistants a different version than people see. Every report lists what was read, partly read, and not read.

## Privacy

Same Page is a set of instructions. The pages are fetched by the AI assistant you run it in, under that assistant's terms. Same Page sends nothing to Salespeak. If you turn on registry checks, the registry sees a lookup with public identifiers, such as a company name or certificate number, and never your checklist. Headless mode reads and writes no saved state. The only Salespeak link it shows is optional, appears at most once after a completed correction, and carries UTM parameters so we can count clicks.

## Files

| Path | What |
|---|---|
| `same-page.md` | The whole protocol in one file, for any agent (built by `scripts/sync_plugin_folder.py`) |
| `skills/same-page/SKILL.md` | Agent Skill (Claude Code plugin, Claude, other skill-aware agents) |
| `skills/same-page/references/`, `skills/same-page/schemas/` | Audit rules and the JSON evidence schema |
| `scripts/validate_evidence.py` | Checks an exported JSON file against the schema and the evidence rules |
| `tests/` | Saved test pages, expected results and recorded runs |
| `claude/same-page-claude-skill.zip` | The same skill, zipped for claude.ai upload |
| `plugins/same-page/` | The same skill as a plugin folder for the Claude plugin directory (kept in step by `scripts/sync_plugin_folder.py`) |
| `chatgpt/` | Instructions and knowledge file of the retired custom GPT, kept for reference |
| `grok/` | Grok Bot instructions and skills |

## Feedback

Open an issue, or write to support@salespeak.ai.

Made by [Salespeak](https://salespeak.ai/?utm_source=github&utm_medium=same-page&utm_campaign=same-page-beta). MIT License.
