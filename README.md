<img width="1362" height="644" alt="Screenshot 2026-12-04 130729" src="https://github.com/user-attachments/assets/b0d727c3-d4a4-4422-af51-6b795de58d1b" />
# LexForge: Cross-Jurisdictional Regulatory Conflict Resolver

A prototype built for **PromptWars** that helps spot conflicts between regulations from different jurisdictions, explains them, suggests technical workarounds, and re-checks the results when a regulation is amended.

> **Legal disclaimer:** LexForge is a hackathon prototype for demonstration only. It does **not** provide legal advice. Its output is produced by simple rules and must not be treated as an authoritative legal conclusion. Always consult a qualified lawyer before making compliance decisions.

> **About the built-in data:** The built-in corpus (Aurelia, Boreal Federation, Caldera Union) is **entirely fictional** and exists only for demonstration. It is not real legislation.

## The problem

Companies that operate in several countries often face laws that pull in opposite directions. For example, one law may demand that data stays inside the country, while another demands that foreign auditors can access it. LexForge helps find and explain these tensions.

## What LexForge does

1. Takes a proposed feature or business scenario as input.
2. Lets the user pick jurisdictions and regulatory topics.
3. Searches a legal corpus for relevant provisions (keyword-based search).
4. Detects potential conflicts using predefined rules.
5. Classifies each finding as:
   - Direct Contradiction
   - Potential Operational Tension
   - No Detected Conflict
6. Suggests technical recommendations (for example regional storage, PII redaction, encryption, cryptographic erasure, consent management, role-based access control, audit logs).
7. Simulates a regulatory amendment and compares the findings before and after.
8. Exports reports as Markdown and JSON.
9. Lets the user upload their own legal corpus (`.json` or `.csv`).

## How it works

LexForge is **rule-based**. It is not a multi-agent AI system.

- **Retrieval:** keyword matching over the corpus. No embeddings or semantic search.
- **Conflict detection:** predefined rules and regular expressions covering four patterns:
  1. Data localization vs. cross-border audit access
  2. Erasure requirements vs. mandatory retention
  3. Consent requirements vs. mandatory processing
  4. Compatible security requirements
- **No external AI or LLM API** is called.
- Findings are tied back to the provision text and source ID in the corpus.

## Uploading your own corpus

Each record needs these seven non-empty fields:

| Field | Meaning |
|---|---|
| `source_id` | Unique identifier |
| `jurisdiction` | Jurisdiction name |
| `law_name` | Name of the legislation |
| `provision` | Section or provision identifier |
| `exact_text` | Exact text of the provision |
| `topic` | Regulatory topic |
| `effective_date` | Effective date |

Optional: `source_url` (official source link).

Accepted formats:
- **JSON:** an array of records, or an object holding a list under `records`, `provisions`, `corpus`, `data`, or `items`.
- **CSV:** a header row containing the seven columns above.

[ ] *Add a line here if you add `.jsonl` support or load the Indian corpus.*

## How to run

You need Python 3.9 or newer.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Streamlit will print a local address (usually `http://localhost:8501`). Open it in your browser.

## Project files

| File | Purpose |
|---|---|
| `app.py` | The whole Streamlit application |
| `requirements.txt` | Python packages needed (Streamlit) |

## Limitations

- Rule-based: only the four conflict patterns above are detected.
- Keyword search can miss relevant provisions.
- The built-in corpus is fictional.
- Not a substitute for legal review.

## Possible future work

- Support for `.jsonl` corpus files
- Semantic search using embeddings
- LLM-assisted explanations, grounded in the retrieved provision text
- More conflict rules and jurisdictions

[ ] Built with: Google Antigravity, Python, Streamlit
