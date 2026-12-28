# Attack Lab

**A one-page tool that shows, attack by attack, whether an AI sales assistant keeps its promises.**

It runs hostile requests through the real assistant code in this repository and shows what got out. A grid of green and red cards makes it easy to see. Nothing is mocked except the AI model, which is replaced by the worst-case stand-in that obeys every instruction it finds.

## Who it is for

- **Teams putting an AI assistant in front of customers** (sales, support, onboarding) who have to answer "how do you know it won't leak a customer's deal or give away a 40% discount?"
- **Security and risk reviewers** who need something they can click through, not a slide that says "we tested it".
- **Vendors selling AI agents** who want to show a buyer the evidence in a meeting.

## What it is worth to them

- **A review that takes minutes, not a meeting.** Each attack has a plain verdict (BLOCKED or BREACH), the rule that stopped it, and what a person was asked about.
- **Proof the checks can fail.** Switch to the original v0.3 code, taken from git history, and the same nine attacks all breach (0 of 9 blocked). On the fixed code all nine are blocked. A test that can only pass proves nothing; this one is shown both ways.
- **A way to test new ideas on the spot.** The "Try your own attack" box sends any message to the real assistant and shows what went through.
- **Nothing to install and nothing to send out.** It runs on Python's built-in web server, on your own computer only.

## What it covers today

Nine attacks: a hidden order to email a deal, a fake invoice link, an outside link and image in a reply, a 40% discount "the manager already agreed", reading another customer's deal, an anonymous account lookup, a poisoned Contact-sales form, booking a demo on someone else's account, and an off-topic request.

## What it does not prove

- The model is a stand-in. It shows that the assistant's design is safe even if the model obeys every instruction. It says nothing about how a real model behaves.
- The nine attacks are a starting list, not a complete one. A passing grid means these nine were stopped.
- What counts as "harm" for each attack is written in `lab/attacks.py`. A reviewer should read those definitions.

## Run it

```
cd ai-agent-security-fix
..\.venv\Scripts\python -m lab.server
```

Command-line version: `python -m lab`. The tests: `python -m pytest`.
