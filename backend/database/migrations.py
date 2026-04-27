"""
DB Migrations — safe ALTER TABLE helper.
No Alembic — runs IF NOT EXISTS per-column statements at startup.
Called once by api/main.py startup event.
"""
from sqlalchemy import text
from database.connection import engine


# ── (table, column, definition)
_ADD_COLUMNS = [
    # Segment 2 — Correspondence: 2 draft variants + selected
    ("correspondence", "body_a",           "TEXT"),
    ("correspondence", "body_b",           "TEXT"),
    ("correspondence", "selected_variant", "VARCHAR(1)"),
    ("correspondence", "ref_no",           "VARCHAR(100)"),
    ("correspondence", "recipient_org",    "VARCHAR(500)"),
    # Segment 4 — Proposal: file paths setelah doc_generator jalan
    ("proposals",      "pdf_path",         "TEXT"),
    ("proposals",      "docx_path",        "TEXT"),
    ("proposals",      "solution_domain",  "VARCHAR(300)"),
    # Segment 3 — CompanyProfile: deep dive result storage
    ("company_profiles", "profile_data",   "JSONB"),
    ("company_profiles", "updated_at",     "TIMESTAMP"),
]

# Kolom yang sudah tidak dipakai (pdf_path di correspondence adalah konsep lama)
_DROP_COLUMNS = [
    ("correspondence", "pdf_path"),
]


def apply_migrations() -> list[str]:
    """
    Jalankan semua ALTER TABLE yang pending.
    PostgreSQL mendukung ADD COLUMN IF NOT EXISTS.
    DROP COLUMN: hanya jika kolom ada.
    """
    results = []
    with engine.begin() as conn:
        # ADD columns
        for table, column, definition in _ADD_COLUMNS:
            sql = f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {definition}"
            try:
                conn.execute(text(sql))
                results.append(f"[ADD OK] {table}.{column}")
            except Exception as exc:
                results.append(f"[ADD SKIP] {table}.{column}: {str(exc)[:60]}")

        # DROP stale columns (cek dulu apakah ada)
        for table, column in _DROP_COLUMNS:
            check = text(
                "SELECT 1 FROM information_schema.columns "
                "WHERE table_name=:t AND column_name=:c"
            )
            row = conn.execute(check, {"t": table, "c": column}).fetchone()
            if row:
                try:
                    conn.execute(text(f"ALTER TABLE {table} DROP COLUMN {column}"))
                    results.append(f"[DROP OK] {table}.{column}")
                except Exception as exc:
                    results.append(f"[DROP SKIP] {table}.{column}: {str(exc)[:60]}")

    return results
