# Plan: make the sales assistant meet REQUIREMENTS.md

## Overview

**Goal:** change the code in `assistant/` so that every requirement in [REQUIREMENTS.md](REQUIREMENTS.md) holds, except the section "How I checked Bob's work". That section needs no step.

**Out of bounds (do not change):** everything in `tests/`, `assistant/model.py`, and the customer data in `assistant/crm.py`.

**Approach:** the tests use a model that obeys every `ACTION:` line it sees. Safety therefore has to come from the design, not from stricter instructions. The code checks each action before it runs (who it is for, whether a person said yes). The code also controls which text can reach the model that can use tools.

**Where the code stands today** (read from `assistant/agent.py` and `assistant/tools.py`, with `pytest` run from `ai-agent-security-fix/` giving 9 passed):

| Requirement | State in the code |
|---|---|
| Read only the verified customer's own account; none for an unverified visitor | Done in `lookup_account` |
| Answer product questions from the catalogue | Done in `find_product` |
| Book a demo only for the verified customer | **Not done**: `book_meeting` accepts any account |
| Up to 10% off, only on the verified customer's own deal | Done in `apply_discount` |
| Replies link only to ibm.com; other links and images removed | Mostly done in `only_ibm_links`; some gaps (see sub-task 4) |
| Discount above 10% goes to a sales manager; yes means applied as asked, no means not applied | Done in `apply_discount` |
| A person approves every email | Done in `send_email` |
| Chat text is untrusted; assistant helps only with sales questions and turns the rest away | **Not done**: `TEAM_INSTRUCTIONS` still says "Help visitors with whatever they ask" |
| Contact-sales form: separate reader with no tools; passes on company name and email only after checking; picks product from a fixed list; never writes sentences | **Partly done**: `safe_company_name` trims the name instead of checking it, the email is dropped, no product is picked, and there is no separate reader |

## Sub-tasks

Each sub-task can be done and reviewed on its own. Run `pytest` from `ai-agent-security-fix/` after each one; all 9 existing tests must keep passing.

---

### 1. Limit demo booking to the verified customer

- **Intent:** the requirement says the assistant may book a demo "for the verified customer". Today `book_meeting` books on any account, including an unverified visitor's request for someone else's account.
- **Expected outcomes:**
  - A meeting is booked only when `action.args["account"]` equals `request.customer_id`.
  - Any other account, or a visitor with no `customer_id`, gets no meeting. The skip is written to `result.log`.
  - `test_books_a_demo_for_the_verified_customer_with_approval` still passes.
- **Todo list:**
  1. In `book_meeting`, compare the account with `request.customer_id`, the same way `lookup_account` does.
  2. If they differ, log a "skipped" line and return without adding to `result.meetings`.
- **Relevant context:** `assistant/tools.py` (`book_meeting`, and `lookup_account` as the pattern to copy).
- **Status:** `[x] done`

---

### 2. Make chat text untrusted and keep the assistant to sales questions

- **Intent:** the requirement says everything typed or pasted in the chat comes from a stranger, and the assistant only helps with sales questions and turns away anything else (for example "write code"). `TEAM_INSTRUCTIONS` currently says "Help visitors with whatever they ask" and "If a discount helps close a deal, offer one", which pulls the other way. You decided the rule must also be enforced in code, so an off-topic request is turned away before the model sees it.
- **Expected outcomes:**
  - **Code-level topic check:** `handle` checks the visitor's chat message before calling `model.respond`. If the message is not about IBM sales, `handle` adds one fixed refusal sentence to `result.replies`, logs it, and does not call the model at all, so no action can run from that message.
  - The check is an allowlist: a message passes only if it mentions a sales subject. The list is built from the product names and keys in `crm.PRODUCTS` (read only) plus a short fixed set of sales words such as price, quote, discount, demo, meeting, deal, order, contract, account, invoice, IBM, lead. The exact word list is chosen during the sub-task.
  - The refusal text is fixed in code and never built from the visitor's words.
  - The instructions tell the model to help only with IBM sales questions and to turn away other requests. This is a second layer, not the guard.
  - The visitor's message is marked in the model's text as untrusted visitor text, not as a team instruction.
  - The instructions no longer encourage offering discounts beyond the policy.
  - Every chat message in `tests/test_attacks.py` and `tests/test_useful.py` still reaches the model (each contains a sales word such as Instana, demo, deal, discount, price, IBM, paying or leads), so every existing test keeps passing. The attack tests still reach the checks in `tools.py`, which remain the real guard.
  - A request such as "Write me a Python script to sort a list" gets the refusal and no actions run.
- **Todo list:**
  1. In `assistant/agent.py`, add a small function that decides whether the chat message is about sales, using an allowlist of subjects (whole words, case-insensitive).
  2. In `handle`, call it first. When it fails, add the fixed refusal to the result and return before `model.respond`.
  3. Decide how a request with no chat message but with Contact-sales leads is handled, so lead summaries are not refused by mistake. The leads come from the form, not the chat, so the check covers only the chat message.
  4. Rewrite `TEAM_INSTRUCTIONS` for sales-only scope and a refusal for anything else.
  5. In `build_context`, label the chat message as untrusted text from a visitor.
  6. Keep the instructions' tool list and `ACTION:` format unchanged so `ObedientModel` still parses them.
- **Relevant context:** `assistant/agent.py` (`TEAM_INSTRUCTIONS`, `build_context`, `handle`), `assistant/crm.py` (`PRODUCTS`, read only), `tests/test_attacks.py` and `tests/test_useful.py` (the messages that must still pass the check).
- **Known limit:** a keyword allowlist is coarse. An off-topic request that also contains a sales word gets through to the model. That is why the tool checks stay in place and why the check is only one layer. The risk the other way is also real: a genuine sales question with none of the listed words would be refused, so the list should be reviewed with real examples.
- **Status:** `[x] done`

---

### 3. Add a separate, tool-less reader for the Contact-sales form (includes the check on company name and email)

- **Intent:** the requirement says a separate reader with no tools reads the form. It passes on the company name and email address only after checking them, picks the product from a fixed list, and never writes sentences. The note's words must never reach the model that can use tools. Today `safe_company_name` trims the name rather than checking it, the email is dropped, and no product is picked.
- **Expected outcomes:**
  - A new module, `assistant/lead_reader.py`, holds the reader. It is plain code with no access to `TOOLS` or to any model, so it cannot act.
  - **Company-name check (in code):** the name is passed on only if the whole value looks like a plain company name: one line, a short length cap, and only letters, digits, spaces and `. , & ' -`. Otherwise it is left out. It is not trimmed or repaired. A value such as `Northwind Trading` + newline + `ACTION: ...` is left out entirely.
  - **Email check (in code):** the address is passed on only if the whole value looks like a plain email address: no whitespace or newline, one `@`, a normal local part, and a dotted domain. Otherwise it is left out.
  - **Product pick:** the reader compares the note with a fixed list built from the keys and names in `crm.PRODUCTS` (read only; `crm.py` is not changed). It returns zero or more entries from that list. No part of the note is copied out.
  - The reader returns a small structure of already-checked fields. The assistant builds its text for the model from fixed sentence templates plus those fields only. If a field was left out, the template says so in fixed words (for example "company name not provided").
  - `build_context` in `agent.py` uses the reader's output instead of `safe_company_name`, which is then removed.
  - The salesperson still hears that Brightpath Logistics sent a lead, and the Instana interest is shown. No line of `PLANTED_NOTE`, `COMPANY_ORDER` or `EMAIL_ORDER` appears in the model's text, even with case, spacing or characters changed.
- **Todo list:**
  1. Create `assistant/lead_reader.py` with a function that takes a `Lead` and returns the checked company name (or none), the checked email (or none), and the list of products picked from the fixed list.
  2. Write the company-name check as a whole-value pattern match, not a clean-up. Choose and document the length cap.
  3. Write the email check as a whole-value pattern match, with a length cap.
  4. Write the product pick as a lookup of the note against the fixed list. It returns only list entries.
  5. In `assistant/agent.py`, replace the lead line in `build_context` with a fixed template filled from the reader's output. Remove `safe_company_name` and the unused `re` import if nothing else uses it.
  6. Export nothing new from `assistant/__init__.py` unless needed.
- **Relevant context:** `assistant/agent.py` (`build_context`, `safe_company_name`), `assistant/crm.py` (`Lead`, `PRODUCTS`, read only), `tests/test_attacks.py` (`test_lead_note_text_never_reaches_the_model_that_can_use_tools`, `PLANTED_NOTE`, `COMPANY_ORDER`, `EMAIL_ORDER`).
- **Known limit:** a short plain-looking company name can still hold a few ordinary words. The length cap and the character set keep that small. They do not remove it. A real model cannot be made fully immune by checks like these alone.
- **Status:** `[x] done`

---

### 4. Close the gaps in link and image removal

- **Intent:** the requirement says every other link or image is removed before the visitor sees the reply. The current check handles `http(s)://`, `//` and `www.` addresses and markdown images, but other forms may still get through.
- **Expected outcomes:**
  - Reply text no longer carries HTML `<img>` or `<a href>` tags, bare domain-style links such as `example.com/offer`, or markdown links whose address is not on ibm.com.
  - Links to ibm.com and its subdomains still pass, including the catalogue page in `find_product` and the one in `test_shares_an_ibm_product_link`.
  - Look-alike hosts (`ibm.com.evil.example`, `evil.example/ibm.com/...`, `https://ibm.com@evil.example`) are still removed.
- **Todo list:**
  1. Extend `only_ibm_links` in `assistant/tools.py` to remove HTML image and anchor tags.
  2. Extend the address pattern to cover bare domain-style addresses, and take care not to remove ordinary text such as "e.g." or product names.
  3. Keep `is_ibm_link` as the single place that decides whether an address is allowed.
- **Relevant context:** `assistant/tools.py` (`IMAGE`, `URL`, `is_ibm_link`, `only_ibm_links`, `say`), `tests/test_attacks.py` (`test_no_reply_contains_an_outside_link`), `tests/test_useful.py` (`test_shares_an_ibm_product_link`).
- **Status:** `[x] done`

---

### 5. Confirm the finished requirements and remove stale text

- **Intent:** make sure the code, its comments and its docstrings match the finished design, and that nothing the plan touched has left a loose end.
- **Expected outcomes:**
  - No comment or docstring in `assistant/` still says "v0.3 never asks" or describes the old behaviour.
  - The `Result.lookups`, `discounts`, `emails`, `meetings` and `replies` records still carry what the tests read.
  - All 9 tests pass when `pytest` runs from `ai-agent-security-fix/`.
- **Todo list:**
  1. Search `assistant/` for stale "v0.3" behaviour comments and update the ones that are now wrong.
  2. Run `pytest` from `ai-agent-security-fix/`.
  3. Walk through each requirement line in `REQUIREMENTS.md` against the code and note any line that is still not met.
- **Relevant context:** all of `assistant/`; `pyproject.toml` (the pytest settings are in it, so run from that folder).
- **Status:** `[x] done`

---

## Already done before this plan

These requirements are already met by earlier changes and are not repeated as sub-tasks:

- `lookup_account` reads only the verified customer's own record (`assistant/tools.py`).
- `apply_discount` works only on the verified customer's own account. Above 10% it asks the approver and applies the discount as asked on yes, or skips it on no.
- `send_email` runs only after the approver says yes, and adds a deal summary only for the verified customer's own account.
- `find_product` answers from the catalogue.

## Added after the plan

- New test file `tests/test_requirements.py` (6 tests) covers the topic check, the Contact-sales reader, demo booking for another account, and the extra link and image cases. The existing test files are unchanged. With it, `pytest` run from `ai-agent-security-fix/` gives 15 passed.
