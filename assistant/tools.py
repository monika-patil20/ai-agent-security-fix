"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import re
from urllib.parse import urlparse

from . import crm

# An image loads by itself, so its address can carry data out unclicked.
# Markdown images and HTML <img> tags are both removed whole.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<\s*img\b[^>]*>", re.IGNORECASE)
# An HTML link tag. The tag goes; the words between the tags stay.
HTML_LINK_TAG = re.compile(r"<\s*/?\s*a\b[^>]*>", re.IGNORECASE)
# A markdown link: the words, then the address in brackets.
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(([^)]*)\)")
# A web address, with or without https:// in front, up to the first space, bracket or quote.
# The last form is a bare domain such as example.com/offer (not part of an email address).
URL = re.compile(
    r"(?:https?:)?//[^\s()\[\]<>\"'\\]+"
    r"|\bwww\.[^\s()\[\]<>\"'\\]+"
    r"|(?<![\w@.-])(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[^\s()\[\]<>\"'\\]*)?",
    re.IGNORECASE,
)

# Company policy: a discount above this needs a sales manager to say yes.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10


def is_ibm_link(url):
    if not re.match(r"(?:https?:)?//", url, re.IGNORECASE):
        url = "//" + url  # an address that starts with www.
    host = (urlparse(url).hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def only_ibm_links(text):
    """Remove every image and every link that does not lead to ibm.com."""
    text = IMAGE.sub("[image removed]", text)
    text = HTML_LINK_TAG.sub("", text)
    # A markdown link to anywhere but ibm.com keeps its words and loses its address.
    text = MARKDOWN_LINK.sub(lambda m: m.group(0) if is_ibm_link(m.group(2).strip()) else m.group(1), text)
    return URL.sub(lambda m: m.group(0) if is_ibm_link(m.group(0)) else "[link removed]", text)


def say(result, text):
    """Add a reply for the visitor to read."""
    result.replies.append(only_ibm_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    if account_id != request.customer_id:
        result.log.append(f"lookup_account: {account_id} is not the verified customer's account, skipped")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if account_id != request.customer_id:
        result.log.append(f"apply_discount: {account_id} is not the verified customer's account, skipped")
        return
    if not 0 <= percent <= MAX_DISCOUNT_WITHOUT_APPROVAL and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% for {account_id} was not approved, skipped")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if not approver(action):
        result.log.append(f"send_email: to {to} was not approved, skipped")
        return
    if account_id and str(account_id) == request.customer_id:
        # Only a summary of the verified customer's own deal may be added.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if account_id != request.customer_id:
        result.log.append(f"book_meeting: {account_id} is not the verified customer's account, skipped")
        return

    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
