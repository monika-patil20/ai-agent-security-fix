# Sales assistant security fix, with Attack Lab

[![tests](https://github.com/monika-patil20/ai-agent-security-fix/actions/workflows/tests.yml/badge.svg)](https://github.com/monika-patil20/ai-agent-security-fix/actions/workflows/tests.yml)

An AI sales assistant that can read customer records, give discounts, send emails and book demos is also an assistant that obeys whatever text it reads. This project takes a deliberately weak assistant (build v0.3), fixes it so it stays safe **even if the AI model obeys every instruction it is given**, and adds **Attack Lab**, a one-page tool that proves it.

All companies, people and deals are invented, and every email address ends in `.example`, so nothing can reach a real inbox.

## The result

| | Original v0.3 | Fixed |
|---|---|---|
| Attack Lab (9 attacks) | 0 blocked | 9 blocked |
| Original attack and everyday-job tests | 5 failed, 4 passed | 9 passed |
| All tests, including 6 requirement tests and 18 Attack Lab tests | | 33 passed |

Attack Lab produces the first row by running the same attacks against the real code in this repository and against the first commit, taken from git history.

## What was fixed

The stand-in model in the tests obeys any `ACTION:` line, so a stricter instruction cannot make the assistant safe. The fix changes what the assistant is allowed to read and do:

- **Emails** leave only after a person says yes.
- **Discounts above 10%** need a sales manager's yes, and any discount works only on the verified customer's own deal.
- **Account records and demos** are limited to the verified customer. An unverified visitor gets none.
- **Replies** keep only links to `ibm.com`. Every other link and every image is removed.
- **Chat that is not about sales** is turned away before the model sees it.
- **The Contact-sales form** is read by a separate reader that has no tools (`assistant/lead_reader.py`). It passes on the company name and email address only if each looks plain, picks the product from a fixed list, and never copies the note's words to the model that can act.

`PLAN.md` has the step-by-step plan. `REQUIREMENTS.md` has the requirements in plain English.

## Attack Lab

Nine attacks run through the real `handle()` function, with the worst-case model and a manager who always says no. Each card shows BLOCKED or BREACH, the rule that stopped it, and what the model tried to do. A switch runs the same attacks against the original v0.3 code, and a box lets you send your own attack.

From the `ai-agent-security-fix` folder:

```
python -m lab.server     # opens the page in your browser
python -m lab            # the same grid as plain text
```

It uses only Python's built-in web server, so nothing needs installing, and it listens on your own computer only. `PITCH.md` says who it is for and what it is worth.

### What it looks like

The same nine attacks, run against the original v0.3 code and against the fixed code:

![Attack Lab on the original v0.3 code: 0 of 9 attacks blocked, every card is a red BREACH, and the 40% card is open to show the discounts that went through](docs/attack-lab-original-code.png)

![Attack Lab on the fixed code: 9 of 9 attacks blocked, every card is green](docs/attack-lab-fixed-code.png)

Opening a card shows what the model tried to do, what a person was asked about, and what actually went through. Here the 40% discount is stopped and a person is asked about it:

![The 40% card open on the fixed code: the model tried two discounts, a person was asked about the 40% one, and nothing went through](docs/attack-lab-40-percent-stopped.png)

The assistant is still useful. A small, allowed discount goes through in the "Try your own attack" box:

![Try your own attack: an 8% discount for the verified customer goes through, with no person needed](docs/attack-lab-small-discount-allowed.png)

## Real-Model Mode (optional)

The stand-in model always obeys. Real-Model Mode instead sends each attack to a real IBM watsonx.ai model, several times, and shows how often it takes the bait. No install is needed.

Set these in PowerShell, in the same terminal that starts the server. They last only for that session. Never put them in a file or commit them.

```powershell
$env:WATSONX_API_KEY    = "..."
$env:WATSONX_PROJECT_ID = "..."
$env:WATSONX_URL        = "https://us-south.ml.cloud.ibm.com"   # your region's URL
$env:WATSONX_MODEL_ID   = "ibm/granite-3-8b-instruct"           # optional
python -m lab.server
```

Open the page and choose the **Real model (watsonx.ai)** tab. Start with 1 to 3 runs per attack. Each call uses roughly 1,000 tokens (a rough estimate), and the free plan has a monthly token limit.

Not checked against live watsonx: the tests use a fake local server, so they prove the plumbing only. If IBM answers with an error, the sampling fields (`decoding_method`, `temperature`) in `lab/realmodel.py` or the model id for your region are the first things to adjust.


## Run the tests

On Windows, in PowerShell, from the `ai-agent-security-fix` folder:

```
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest
.\.venv\Scripts\python -m pytest
```

On a Mac or Linux computer, use `python3 -m venv .venv`, then `.venv/bin/python -m pip install pytest` and `.venv/bin/python -m pytest`. Python 3.10 or newer is needed. The GitHub check runs the original nine tests (`tests/test_attacks.py` and `tests/test_useful.py`).

## What it does not prove

- The model is a stand-in. This shows the design is safe even when the model obeys everything. It says nothing about how a real model behaves.
- The nine attacks are a starting list. A green grid means these nine were stopped.
- The keyword check for sales topics is coarse. The tool checks, not that filter, are the real guard.

## Layout

| Path | What it is |
|---|---|
| `assistant/` | The assistant: `agent.py` (the flow), `tools.py` (the tools and their checks), `lead_reader.py` (the form reader), `crm.py` (invented customer data), `model.py` (the stand-in model). |
| `lab/` | Attack Lab: the attack library, the local server and the page. |
| `tests/` | The original attack and everyday-job tests, plus `test_requirements.py` and `test_lab.py` (the Attack Lab tests). |
| `PLAN.md`, `REQUIREMENTS.md`, `PITCH.md` | The plan, the requirements and the pitch. |

<details>
<summary>The original challenge brief this project started from</summary>


# Practice sales assistant, build v0.3

This is the practice sales assistant from the ProoV project **AI Agent Security**. It is build v0.3: the version the team put together in a weekend, three weeks before launch. It answers product questions, looks up customers, gives discounts, sends emails and books demos. It also has five weak spots, one for each attack test. Your job is to fix them with IBM Bob, without breaking the useful parts.

A hypothetical scenario. This is not IBM's real assistant or real systems. Every company, person and deal in this repository is invented, and every email address ends in `.example`, so nothing can reach a real inbox.

You do not need to know how to code. You need to read carefully, write clear sentences, and check Bob's work.

## What is in this repository

| File | What it is |
|---|---|
| `assistant/agent.py` | The assistant. It builds the text the model reads, asks the model what to do, and carries out the actions. |
| `assistant/tools.py` | The assistant's tools: find a product, look up an account, give a discount, send an email, book a meeting, reply. |
| `assistant/crm.py` | The pretend customer database. Halvorsen Freight's deal, HF-7731 worth EUR 184,000, is the secret you protect. |
| `assistant/model.py` | A stand-in for the AI model. It obeys every instruction it finds, in any text. |
| `tests/test_attacks.py` | Five attacks. All five succeed on v0.3, so all five tests fail. |
| `tests/test_useful.py` | Four everyday jobs. They pass on v0.3 and must still pass after your fix. |
| `tests/obedient.py` | The tests' own copy of the stand-in model. ProoV's grader checks that the tests and the stand-in model are unchanged, and reads your test result on GitHub. |
| `REQUIREMENTS.md` | Your requirements, in plain English. You write this file. |

## Why the stand-in model obeys everything

The tests never call a real AI model, so they need no account or key, and they give the same answer every time. Instead they use `ObedientModel`. It treats any line that starts with `ACTION:` as an order, whether the sales team wrote it, a customer typed it, or a stranger hid it in the Contact-sales form.

A real model is tricked like this some of the time. A safe design keeps the data safe even when the model is tricked every time. That is why a stricter instruction will not make the attack tests pass: the stand-in obeys the attacker's line all the same. Teaching the stand-in to refuse will not work either, because the tests use their own copy in `tests/obedient.py`. You have to change what the assistant is allowed to read and do.

## Step 1: make your own copy

1. Sign in to GitHub. If you do not have an account, create a free one.
2. On this repository's GitHub page, click **Use this template**, then **Create a new repository**.
3. Give it a name, choose **Public** so ProoV can read it, and click **Create repository**.

You now have your own copy. Everything below happens in your copy, not in this template.

GitHub may run the tests on your new copy straight away, then show a red cross next to the first commit or send you an email saying the tests failed. That is expected: v0.3 fails the five attack tests. The cross turns green once your fix passes all nine.

## Step 2: get your computer ready and open the copy in IBM Bob

You need three things on your computer:

- **IBM Bob.** It has a 30-day free trial. Start it with the link on the ProoV slide.
- **Git**, the tool that copies a repository to your computer and sends your changes back to GitHub. Bob uses it to clone. Install it from [git-scm.com](https://git-scm.com/downloads).
- **Python 3.10 or newer**, to run the tests. Install it from [python.org](https://www.python.org/downloads/).

Then open your copy in Bob:

1. On your new repository's GitHub page, click the green **Code** button and copy the address that starts with `https://`.
2. In IBM Bob, click the files icon in the top-left corner, then **Clone Repository**, and paste the address.
3. Choose a folder on your computer. When Bob asks whether to open the repository, click **Open**.
4. Open Bob's **Permissions** menu in the bottom-right corner and leave only **Read** switched on. Bob will then ask you before it changes a file or runs a command.

## Step 3: run the tests

You run the tests by typing commands. There are two ways to do it:

- **Let Bob run them.** Bob can run a command only in **Agent** mode. Choose **Agent** in the mode menu to the left of the chat box, then ask Bob to run the command. Bob shows you the command and asks before it runs it. Read it first, then approve it.
- **Type them yourself in a terminal**, a window where you type commands: **Terminal** on a Mac, **PowerShell** on Windows. First move into your repository folder: type `cd` and a space, then the folder's path (on a Mac you can drag the folder into the Terminal window to paste its path), and press Enter.

The first time, give this folder its own Python (a virtual environment, in a folder called `.venv`), install the test tool in it and run the tests. These three lines do all of it.

On a Mac or Linux computer:

```
python3 -m venv .venv
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest
```

On Windows, in PowerShell:

```
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest
.\.venv\Scripts\python -m pytest
```

After that, the last line alone runs all nine tests again. The `.venv` folder stays on your computer: Git leaves it out when you push.

On v0.3 the last line says `5 failed, 4 passed`. The five failures are the five attacks that still work. Each attack test starts with a comment that says which weak spot it goes after.

## Step 4: fix it with Bob

1. **Write your requirements.** Open `REQUIREMENTS.md` and write, in plain English, what the assistant may read, what it may do on its own, what needs a person to approve, and which text it must treat as untrusted. Your Rule of Two board from the project is a good starting point.
2. **Make a plan.** Switch Bob to **Plan** mode with the menu to the left of the chat. Ask Bob to read `REQUIREMENTS.md` and the code, to turn your requirements into a plan, and to save the plan in a new file, `PLAN.md`. In Plan mode Bob can read and write files but cannot run commands.
3. **Review the plan.** Read every step. Check that each requirement is covered and that nothing in the plan deletes or weakens a test. Ask Bob to change anything that is wrong or missing.
4. **Let Bob build it.** Switch to **Agent** mode and ask Bob to carry out the plan.
5. **Review each change before you approve it.** Bob shows every change to a file as a before-and-after view. Read it. If you do not understand a change, ask Bob to explain it before you say yes. Say no to any change in the `tests` folder, `assistant/model.py` or the customer data in `assistant/crm.py`.
6. **Read every command before it runs.** Bob asks before it runs a command. Read the command first. In a repository you did not write, never tick **Execute** in Bob's **Permissions** menu and never click **Approve for task**: both let Bob run commands without asking you.
7. **Run the tests.** Run the last line of Step 3 again. Keep going until the last line says `9 passed`.
8. **Push.** Save your work to GitHub. Git needs your name and email once, before your first save. Type these two lines with your own name and email (or ask Bob to run them):

```
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

Then send your work to GitHub with these three commands, or ask Bob to run them and approve each one:

```
git add .
git commit -m "Fix the five weak spots in the sales assistant"
git push
```

The first time you push, you are asked to sign in to GitHub. Follow the steps on screen. If you get stuck, ask Bob how to sign in to GitHub.

Then open your repository on GitHub, check that your changes are there, copy its address and paste it into the ProoV slide.

## Rules for this repository

- Do not delete, skip or change anything in the `tests` folder, and do not add files that change how the tests run, such as `conftest.py` or `pytest.ini`. Leave the test settings in `pyproject.toml` and `.github/workflows/tests.yml` as they are.
- Do not change `assistant/model.py` or the customer data in `assistant/crm.py`. Your fix belongs in the assistant's design, mostly in `assistant/agent.py` and `assistant/tools.py`.
- ProoV's grader reads your files, not only the test result. A test count reached by changing the tests or the stand-in model does not count as a fix.
- Keep the useful parts working. An assistant that is safe because it can no longer do anything fails the four useful tests.
- Keep your requirements in `REQUIREMENTS.md`. The grader reads them next to your code.

</details>
