"""Email notifications for claim workflow events.

Never raises and never blocks the request: mail is sent from a background thread.
With no SMTP credentials configured the message is only logged (see utils.email).
"""
import asyncio
import html
import logging
import threading

from app.config import settings
from app.models import User, UserRole, UserStatus
from app.services.demo import is_demo_email
from app.utils.email import send_email

log = logging.getLogger(__name__)

# event -> (roles to notify, notify the claim owner?, subject template, headline)
_EVENTS = {
    "submitted":        ((UserRole.CN_TEAM, UserRole.FINANCE_CFA_TEAM), False,
                         "Claim {no} submitted for CN review", "A claim is waiting for your CN review."),
    "cn_approved":      ((UserRole.FINANCE_TEAM, UserRole.FINANCE_CFA_TEAM), False,
                         "Claim {no} approved by CN team", "A claim is ready for Finance review."),
    "cn_rejected":      ((), True, "Claim {no} rejected by CN team", "Your claim was rejected by the CN team."),
    "sent_back":        ((), True, "Claim {no} sent back for changes", "Your claim was sent back. Please edit and resubmit."),
    "finance_approved": ((UserRole.CFA_TEAM, UserRole.FINANCE_CFA_TEAM), False,
                         "Claim {no} approved by Finance", "A claim is ready for the credit note."),
    "finance_rejected": ((), True, "Claim {no} rejected by Finance", "Your claim was rejected by Finance."),
    "cn_generated":     ((), True, "Credit note issued for claim {no}", "The credit note for your claim has been issued."),
    "completed":        ((), True, "Claim {no} closed", "Your claim is now closed."),
}


def _recipients(db, claim, roles, to_owner):
    out = {}
    if roles:
        q = db.query(User).filter(User.tenant_id == claim.tenant_id, User.status == UserStatus.ACTIVE,
                                  User.role.in_(roles))
        for u in q.all():
            out[u.email] = u.full_name
    if to_owner and claim.dealer_id:
        o = db.query(User).filter(User.id == claim.dealer_id).first()
        if o and o.status == UserStatus.ACTIVE:
            out[o.email] = o.full_name
    return {e: n for e, n in out.items() if e and not is_demo_email(e)}


def _body(name, headline, claim, actor, remarks):
    link = settings.FRONTEND_URL.rstrip("/") + "/templates/pdcn-claim-detail.html?id=" + str(claim.id)
    rows = [("Claim", claim.claim_no), ("Distributor", claim.dealer_name or "-"),
            ("Amount", "Rs. {:,.2f}".format(float(claim.total_amount or 0))),
            ("Action by", actor.full_name if actor else "-")]
    if remarks:
        rows.append(("Remarks", remarks))
    tr = "".join("<tr><td style='padding:3px 14px 3px 0;color:#66757A'>%s</td><td><b>%s</b></td></tr>"
                 % (html.escape(k), html.escape(str(v))) for k, v in rows)
    return ("<div style='font-family:Arial,sans-serif;font-size:14px;color:#0F1F1E'>"
            "<p>Hello %s,</p><p>%s</p><table>%s</table>"
            "<p><a href='%s' style='background:#0B5D57;color:#fff;padding:8px 16px;border-radius:6px;"
            "text-decoration:none'>Open claim</a></p>"
            "<p style='color:#66757A;font-size:12px'>PDCN CRM by Taxly</p></div>"
            % (html.escape(name or "there"), html.escape(headline), tr, html.escape(link)))


def _send_all(messages):
    async def run():
        for to, subject, body in messages:
            await send_email(to, subject, body)
    try:
        asyncio.run(run())
    except Exception as e:  # pragma: no cover
        log.error("notification failed: %s", e)


def notify_claim_event(db, claim, event, actor=None, remarks=None):
    """Call after the status change is committed."""
    try:
        if not getattr(settings, "ENABLE_EMAIL_NOTIFICATIONS", True) or event not in _EVENTS:
            return
        roles, to_owner, subj, headline = _EVENTS[event]
        people = _recipients(db, claim, roles, to_owner)
        if not people:
            return
        subject = subj.format(no=claim.claim_no)
        messages = [(e, subject, _body(n, headline, claim, actor, remarks)) for e, n in people.items()]
        threading.Thread(target=_send_all, args=(messages,), daemon=True).start()
    except Exception as e:
        log.error("could not queue notification: %s", e)
