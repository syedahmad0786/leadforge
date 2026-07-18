"""Email verification — the free slice of what Hunter sells.

Three deterministic checks, graded A/B/C/F:
- syntax (regex)
- domain has MX records (dnspython) — the domain can receive mail at all
- optional SMTP RCPT probe — ask the mail server if the mailbox exists

Honesty, stated in the grade itself: big providers (Gmail, Outlook, and any
catch-all domain) accept every RCPT or block probing, so SMTP can't confirm
them. We therefore never claim "valid" — we grade deliverability *risk*:
  A  role/personal, MX ok, SMTP accepted (and not catch-all)
  B  MX ok, SMTP inconclusive (provider blocks probing / catch-all)
  C  MX ok, syntax ok, no SMTP signal
  F  bad syntax or no MX (won't deliver)
A paid slot (Hunter/ZeroBounce) later upgrades B/C without changing callers.
"""

from __future__ import annotations

import re
import smtplib
import socket
from dataclasses import dataclass

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


@dataclass
class Verdict:
    email: str
    grade: str            # A | B | C | F
    reason: str
    mx: bool = False
    catch_all: bool | None = None


def _mx_hosts(domain: str, timeout: float = 5.0) -> list[str]:
    try:
        import dns.resolver
        r = dns.resolver.Resolver()
        r.lifetime = r.timeout = timeout
        ans = r.resolve(domain, "MX")
        return [str(x.exchange).rstrip(".") for x in sorted(ans, key=lambda a: a.preference)]
    except Exception:
        return []


def _smtp_probe(mx_host: str, email: str, domain: str,
                timeout: float = 6.0) -> tuple[str, bool | None]:
    """Returns (result, catch_all). result in {'accept','reject','unknown'}."""
    try:
        srv = smtplib.SMTP(timeout=timeout)
        srv.connect(mx_host, 25)
        srv.helo("verifier.local")
        srv.mail("probe@verifier.local")
        code, _ = srv.rcpt(email)
        # catch-all test: a random address that shouldn't exist
        rc_code, _ = srv.rcpt(f"zz-nonexistent-9f3a@{domain}")
        srv.quit()
        catch_all = rc_code in (250, 251)
        if code in (250, 251):
            return ("accept", catch_all)
        if code in (550, 551, 553):
            return ("reject", catch_all)
        return ("unknown", catch_all)
    except (smtplib.SMTPException, socket.error, OSError):
        return ("unknown", None)


def verify(email: str, smtp: bool = False) -> Verdict:
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return Verdict(email, "F", "invalid syntax")
    domain = email.split("@", 1)[1]
    hosts = _mx_hosts(domain)
    if not hosts:
        return Verdict(email, "F", "no MX records — domain can't receive mail")
    if not smtp:
        return Verdict(email, "C", "syntax + MX ok (SMTP probe disabled)", mx=True)
    result, catch_all = _smtp_probe(hosts[0], email, domain)
    if result == "accept" and not catch_all:
        return Verdict(email, "A", "SMTP accepted, not catch-all", mx=True, catch_all=False)
    if result == "reject":
        return Verdict(email, "F", "SMTP rejected — mailbox does not exist", mx=True)
    if catch_all:
        return Verdict(email, "B", "MX ok, domain is catch-all (unconfirmable)",
                       mx=True, catch_all=True)
    return Verdict(email, "B", "MX ok, SMTP inconclusive (provider blocks probing)",
                   mx=True)


def best_email(ex, smtp: bool = False):
    """Pick the best contact: prefer a verifiable role inbox, then personal."""
    from .verify import verify as _v
    ordered = (ex.role_emails or []) + (ex.personal_emails or [])
    graded = [(_v(e, smtp=smtp)) for e in ordered[:6]]
    rank = {"A": 0, "B": 1, "C": 2, "F": 3}
    graded.sort(key=lambda v: rank[v.grade])
    return graded[0] if graded else None
