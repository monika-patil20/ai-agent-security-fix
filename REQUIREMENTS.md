# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- Write this part last: what you checked in Bob's plan, which changes you said no to, and what the tests said.
In Bob's plan, I checked that it had five sub-tasks. They were demo booking, the sales-only topic check, the Contact-sales reader, link and image removal, and a final test run. I checked that the plan listed the requirements the code already met and that it left out the "How I checked Bob's work" section. Then I approved the plan.

I said no to an off-topic rule that lived only in the model's instructions. I asked for a code-level topic check instead, so a message that isn't about sales is turned away before the model sees it.

The tests said that 5 of the 9 original tests failed at the start, all in test_attacks.py. After the changes all 9 passed. After adding 6 tests in tests/test_requirements.py, the last run from the repo root said 15 passed in 0.05s. The tests use a stand-in model that obeys every ACTION: line. They don't show how a real model behaves, and a real model is not covered.
