"""Live demo workspace.

A separate tenant holding sample users and claims so prospects can try every role
without signing up. Demo users have random, unknown passwords (nobody can log in to
them normally); access is only through POST /auth/demo-login. The sample data is
rebuilt automatically every DEMO_RESET_HOURS so visitors always see a clean example.
"""
import secrets
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.auth.security import hash_password
from app.models import (
    Tenant, User, PDCNClaim, PDCNLineItem, PDCNApprovalLog, CreditNote,
    SalesRegisterBatch, SalesRegister, ActivityLog, LoginLog,
)

DEMO_DOMAIN = "demo.taxlyindia.com"
DEMO_SLUG = "demo-workspace"
DEMO_COMPANY = "Demo Workspace"

# role key (used by the UI) -> (user role, email local part, display name)
DEMO_ROLES = {
    "distributor": ("dealer", "distributor", "Demo Distributor"),
    "cn_team": ("cn_team", "cn", "Demo CN Team"),
    "finance": ("finance_team", "finance", "Demo Finance"),
    "cfa": ("cfa_team", "cfa", "Demo CFA"),
    "admin": ("tenant_admin", "admin", "Demo Organisation Admin"),
}

_PRODUCTS = [
    ("Suture 3-0 Silk", "P111", "MAT9011", "BR1", "412.00", "150.00"),
    ("Surgical Gloves L", "P204", "MAT9120", "BR2", "186.00", "120.00"),
    ("IV Cannula 20G", "P318", "MAT9302", "BR1", "64.50", "48.00"),
    ("Bone Cement 40g", "P422", "MAT9455", "BR3", "2480.00", "2150.00"),
    ("Syringe 5ml", "P507", "MAT9588", "BR2", "7.80", "5.20"),
]

# (status, number of line items, qty multiplier, manual invoice?, days ago)
_PLAN = [
    ("draft", 2, 1, False, 1),
    ("draft", 1, 2, False, 2),
    ("submitted", 3, 1, False, 3),
    ("submitted", 2, 2, True, 3),
    ("submitted", 1, 3, False, 4),
    ("cn_approved", 2, 2, False, 6),
    ("cn_approved", 3, 1, False, 7),
    ("finance_approved", 2, 3, False, 9),
    ("finance_approved", 1, 4, False, 10),
    ("sent_back", 2, 1, False, 11),
    ("cn_rejected", 1, 1, False, 12),
    ("cn_generated", 3, 2, False, 15),
    ("completed", 2, 3, False, 20),
    ("completed", 1, 5, False, 24),
]

_ORDER = ["draft", "submitted", "cn_approved", "finance_approved", "cn_generated", "completed"]


def is_demo_email(email: str) -> bool:
    return bool(email) and email.lower().endswith("@" + DEMO_DOMAIN)


def _ensure_users(db: Session, tenant: Tenant) -> dict:
    users = {}
    for key, (role, local, name) in DEMO_ROLES.items():
        email = f"{local}@{DEMO_DOMAIN}"
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(
                tenant_id=tenant.id, full_name=name, email=email,
                hashed_password=hash_password(secrets.token_urlsafe(24)),
                role=role, status="active", email_verified=True,
                must_change_password=False,
            )
            if role == "dealer":
                u.dealer_series = "NSP"
                u.sap_code = "10023675"
                u.business_group = "Surgical"
                u.region = "North"
                u.city = "New Delhi"
                u.state = "Delhi"
                u.credit_check = "Green"
                u.distributor_name = "Northstar Pharma Distributors"
            db.add(u)
        users[key] = u
    db.flush()
    return users


def _log(db, claim, action, frm, to, user, role, remarks, when):
    db.add(PDCNApprovalLog(
        claim_id=claim.id, action=action, from_status=frm, to_status=to,
        actioned_by=user.id, actioned_by_name=user.full_name,
        actioned_by_role=role, remarks=remarks, created_at=when,
    ))


def _seed_claims(db: Session, tenant: Tenant, users: dict):
    now = datetime.utcnow()
    mon = now.strftime("%b").upper()
    yy = now.strftime("%y")
    dealer = users["distributor"]
    for i, (status, n_items, mult, manual, days_ago) in enumerate(_PLAN, start=1):
        created = now - timedelta(days=days_ago, hours=i)
        claim = PDCNClaim(
            tenant_id=tenant.id, claim_no=f"NSP-SD-{mon}-{yy}-{i:03d}",
            dealer_id=dealer.id, dealer_name=dealer.distributor_name,
            dealer_code=dealer.sap_code, request_date=created,
            region=dealer.region, state=dealer.state, sales_person="Rohan Mehta",
            claim_type="pdcn", status=status, created_by=dealer.id,
            created_at=created, updated_at=created,
            submitted_at=None if status == "draft" else created + timedelta(hours=1),
            has_manual_invoice=manual,
        )
        db.add(claim)
        db.flush()
        total_qty, total_amt = 0, Decimal("0")
        for j in range(n_items):
            name, pcode, mcode, brand, purchase, allowed = _PRODUCTS[(i + j) % len(_PRODUCTS)]
            qty = (6 + 4 * ((i + j) % 4)) * mult
            diff = (Decimal(purchase) - Decimal(allowed)).quantize(Decimal("0.01"))
            line = (diff * qty).quantize(Decimal("0.01"))
            db.add(PDCNLineItem(
                claim_id=claim.id, sap_material_code=mcode, brand_code=brand,
                invoice_no=f"ZB{4000 + i * 10 + j}", is_manual_invoice=(manual and j == 0),
                invoice_date=created - timedelta(days=30), product_name=name,
                product_code=pcode, quantity=qty, purchase_price=Decimal(purchase),
                invoice_rate=Decimal(allowed), claim_rate=Decimal(purchase),
                difference_amt=diff, total_claim_amt=line,
                billed_to="City General Hospital",
            ))
            total_qty += qty
            total_amt += line
        claim.total_qty = total_qty
        claim.total_amount = total_amt

        # approval history that matches the status
        if status == "draft":
            continue
        t = created + timedelta(hours=1)
        _log(db, claim, "SUBMITTED", "draft", "submitted", dealer, "dealer", None, t)
        reached = status
        if status in ("cn_rejected",):
            claim.cn_remarks = "Invoice date falls outside the claim window. Please correct and resubmit."
            claim.cn_actioned_by, claim.cn_actioned_at = users["cn_team"].id, t + timedelta(hours=5)
            _log(db, claim, "CN_REJECTED", "submitted", "cn_rejected", users["cn_team"], "cn_team", claim.cn_remarks, t + timedelta(hours=5))
            continue
        if status == "sent_back":
            claim.cn_remarks = "Quantity on line 1 does not match the sales register. Please review."
            claim.cn_actioned_by, claim.cn_actioned_at = users["cn_team"].id, t + timedelta(hours=5)
            _log(db, claim, "SENT_BACK", "submitted", "sent_back", users["cn_team"], "cn_team", claim.cn_remarks, t + timedelta(hours=5))
            continue
        if reached == "submitted":
            continue
        claim.cn_actioned_by, claim.cn_actioned_at = users["cn_team"].id, t + timedelta(hours=5)
        claim.cn_remarks = "Verified against distributor documents."
        _log(db, claim, "CN_APPROVED", "submitted", "cn_approved", users["cn_team"], "cn_team", claim.cn_remarks, t + timedelta(hours=5))
        if reached == "cn_approved":
            continue
        claim.fin_actioned_by, claim.fin_actioned_at = users["finance"].id, t + timedelta(hours=20)
        claim.finance_remarks = "Quantities within the sales register."
        _log(db, claim, "FINANCE_APPROVED", "cn_approved", "finance_approved", users["finance"], "finance_team", claim.finance_remarks, t + timedelta(hours=20))
        if reached == "finance_approved":
            continue
        claim.cfa_actioned_by, claim.cfa_actioned_at = users["cfa"].id, t + timedelta(hours=30)
        db.add(CreditNote(
            claim_id=claim.id, tenant_id=tenant.id, cn_number=f"CN/{yy}/{i:04d}",
            cn_date=t + timedelta(hours=30), cn_amount=str(total_amt),
            remarks="Credit note issued.", created_by=users["cfa"].id,
        ))
        _log(db, claim, "CN_GENERATED", "finance_approved", "cn_generated", users["cfa"], "cfa_team", "Credit note issued.", t + timedelta(hours=30))
        if reached == "completed":
            _log(db, claim, "COMPLETED", "cn_generated", "completed", users["cfa"], "cfa_team", "Closed.", t + timedelta(hours=36))
    key = now.strftime("%Y-%m")
    rows = 0
    for d in range(1, 9):
        for pi, (pname, pcode, _mat, _br, price, _allowed) in enumerate(_PRODUCTS):
            db.add(SalesRegister(
                tenant_id=tenant.id, upload_batch=key, invoice_no=f"ZB{4000 + d}",
                invoice_date=now - timedelta(days=d + 20), dealer_id=dealer.id,
                dealer_name=dealer.distributor_name, dealer_code=dealer.sap_code,
                product_name=pname, product_code=pcode, batch_no=f"B{d}{pi}",
                quantity=20 + 7 * pi + d, rate=price, uploaded_by=users["finance"].id,
            ))
            rows += 1
    db.add(SalesRegisterBatch(
        tenant_id=tenant.id, batch_key=key, month_label=now.strftime("%B %Y"),
        uploaded_by=users["finance"].id, row_count=rows,
    ))
    # Sample audit trail so the log pages are not empty
    events = [
        ("distributor", "CREATE_CLAIM", "claim", "Created claim NSP-SD-%s-%s-001" % (mon, yy), 1),
        ("distributor", "SUBMIT_CLAIM", "claim", "Submitted claim NSP-SD-%s-%s-003" % (mon, yy), 3),
        ("cn_team", "CN_APPROVE", "claim", "Approved claim NSP-SD-%s-%s-006" % (mon, yy), 6),
        ("finance", "UPLOAD_SALES_REGISTER", "sales_register", "Uploaded %d rows for %s" % (rows, now.strftime("%B %Y")), 8),
        ("finance", "FINANCE_APPROVE", "claim", "Approved claim NSP-SD-%s-%s-008" % (mon, yy), 9),
        ("cfa", "CN_GENERATED", "claim", "Issued credit note for NSP-SD-%s-%s-012" % (mon, yy), 12),
        ("admin", "CREATE_USER", "user", "Created cn@%s as cn_team" % DEMO_DOMAIN, 14),
    ]
    for who, action, res, details, ago in events:
        db.add(ActivityLog(user_id=users[who].id, tenant_id=tenant.id, action=action, resource=res,
                           details=details, ip_address="203.0.113.10", created_at=now - timedelta(days=ago)))
    for who in ("distributor", "cn_team", "finance", "cfa", "admin"):
        db.add(LoginLog(user_id=users[who].id, tenant_id=tenant.id, email=users[who].email,
                        ip_address="203.0.113.10", success=True, created_at=now - timedelta(hours=2)))


def _wipe_claims(db: Session, tenant: Tenant):
    for model in (SalesRegister, SalesRegisterBatch, ActivityLog, LoginLog):
        db.query(model).filter(model.tenant_id == tenant.id).delete(synchronize_session=False)
    for c in db.query(PDCNClaim).filter(PDCNClaim.tenant_id == tenant.id).all():
        if c.credit_note:
            db.delete(c.credit_note)
        db.delete(c)
    db.flush()


def ensure_demo_workspace(db: Session, reset_hours: int = 6) -> dict:
    """Create the demo tenant/users if missing and rebuild sample data when stale.
    Returns {role_key: User}."""
    tenant = db.query(Tenant).filter(Tenant.slug == DEMO_SLUG).first()
    if not tenant:
        tenant = Tenant(
            company_name=DEMO_COMPANY, slug=DEMO_SLUG, status="active",
            trial_start=datetime.utcfromtimestamp(0),
            trial_end=datetime.utcnow() + timedelta(days=3650),
        )
        db.add(tenant)
        db.flush()
    users = _ensure_users(db, tenant)
    stale = tenant.trial_start < datetime.utcnow() - timedelta(hours=reset_hours)
    if not stale and not db.query(SalesRegister).filter_by(tenant_id=tenant.id).first():
        stale = True   # older demo data without a sales register or logs
    if stale:
        _wipe_claims(db, tenant)
        _seed_claims(db, tenant, users)
        tenant.trial_start = datetime.utcnow()   # used as "seeded at"
    db.commit()
    return users
