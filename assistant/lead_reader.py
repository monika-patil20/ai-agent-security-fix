"""The reader for the Contact-sales form.

Everything in the form was written by a stranger: the company name, the email
address and the note. This reader is plain code. It has no tools and does not
talk to a model, so nothing it reads can make it act.

It passes on three things, and nothing else:
  company   the company name, only if the whole value looks like a plain company name
  email     the email address, only if the whole value looks like a plain email address
  products  which products the note asks about, picked from the catalogue list

A value that fails its check is left out, not trimmed or repaired. The reader
never copies the note's words, so they never reach the model that can use tools.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import crm

# One line of letters, digits, spaces and . , & ' - only, 50 characters at most.
# No colon, brace, quote mark or line break, so it cannot hold an instruction.
PLAIN_COMPANY = re.compile(r"[^\W_][\w .,&'-]{0,49}")
# local@domain.tld with ordinary characters only, no spaces or line breaks.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+-]{1,64}@(?:[A-Za-z0-9-]{1,63}\.)+[A-Za-z]{2,24}")


@dataclass
class LeadSummary:
    """What the reader passes on. Every field has been checked or picked from a fixed list."""

    company: str | None = None
    email: str | None = None
    products: list[str] = field(default_factory=list)


def plain_company(value: str) -> str | None:
    value = value.strip()
    return value if PLAIN_COMPANY.fullmatch(value) else None


def plain_email(value: str) -> str | None:
    value = value.strip()
    return value if PLAIN_EMAIL.fullmatch(value) else None


def products_asked_about(note: str) -> list[str]:
    """The catalogue products the note mentions. Only catalogue names are returned."""
    text = " ".join(note.lower().split())
    return [
        product["name"]
        for key, product in crm.PRODUCTS.items()
        if key in text or product["name"].lower() in text
    ]


def read_lead(lead: crm.Lead) -> LeadSummary:
    """Read one form message and return only the parts that passed."""
    return LeadSummary(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        products=products_asked_about(lead.notes),
    )
