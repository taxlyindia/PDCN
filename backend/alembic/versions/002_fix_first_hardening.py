"""Fix-first hardening: Numeric money, manual-invoice flag, forced password change,
per-tenant unique claim numbers, performance indexes.

Idempotent: safe to run on a database already migrated by migrate.py.

Revision ID: 002_fix_first_hardening
Revises: 001_add_dual_role_fields
"""
from alembic import op

revision = '002_fix_first_hardening'
down_revision = '001_add_dual_role_fields'
branch_labels = None
depends_on = None

MONEY = {
    "pdcn_claims": ["total_amount"],
    "pdcn_line_items": ["purchase_price", "invoice_rate", "claim_rate", "difference_amt", "total_claim_amt"],
}


def upgrade():
    for table, cols in MONEY.items():
        for c in cols:
            cleaned = f"regexp_replace({c}, '[^0-9.-]', '', 'g')"
            op.execute(f"""
            DO $$ BEGIN
              IF (SELECT data_type FROM information_schema.columns
                  WHERE table_name='{table}' AND column_name='{c}') <> 'numeric' THEN
                ALTER TABLE {table} ALTER COLUMN {c} DROP DEFAULT;
                ALTER TABLE {table} ALTER COLUMN {c} TYPE NUMERIC(14,2) USING CASE
                  WHEN {c} IS NULL THEN NULL
                  WHEN {cleaned} ~ '^-?[0-9]+(\\.[0-9]*)?$' THEN ({cleaned})::NUMERIC(14,2)
                  ELSE 0 END;
              END IF;
            END $$;""")
    op.execute("ALTER TABLE pdcn_claims ALTER COLUMN total_amount SET DEFAULT 0")
    op.execute("ALTER TABLE pdcn_claims ADD COLUMN IF NOT EXISTS has_manual_invoice BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS must_change_password BOOLEAN NOT NULL DEFAULT FALSE")
    op.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMP")
    op.execute("ALTER TABLE pdcn_claims DROP CONSTRAINT IF EXISTS pdcn_claims_claim_no_key")
    op.execute("""DO $$ BEGIN
      IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname='uq_pdcn_claim_tenant_no') THEN
        ALTER TABLE pdcn_claims ADD CONSTRAINT uq_pdcn_claim_tenant_no UNIQUE (tenant_id, claim_no);
      END IF; END $$;""")
    op.execute("CREATE INDEX IF NOT EXISTS ix_pdcn_claims_tenant_status ON pdcn_claims (tenant_id, status)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_pdcn_claims_dealer ON pdcn_claims (dealer_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_pdcn_line_items_claim ON pdcn_line_items (claim_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_sales_register_tenant_invoice ON sales_register (tenant_id, invoice_no)")


def downgrade():
    op.execute("DROP INDEX IF EXISTS ix_sales_register_tenant_invoice")
    op.execute("DROP INDEX IF EXISTS ix_pdcn_line_items_claim")
    op.execute("DROP INDEX IF EXISTS ix_pdcn_claims_dealer")
    op.execute("DROP INDEX IF EXISTS ix_pdcn_claims_tenant_status")
    # Money columns are intentionally not converted back to text.
