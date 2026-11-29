"""Keep only the mutants inside the lend and return rule code (Area 1, Hafsa).

Cosmic Ray makes a mutant for every operator at every place in a file. This script
deletes the mutants that are NOT inside the line ranges below, so the run only
mutates the business rules and finishes in a reasonable time.

Usage (inside the container, from the folder that holds a copy of library/):
    python filter_session.py /tmp/services.sqlite

The line ranges are for the baseline commit 41387855b3154761925b4eb8a00660e7e661a5c8.
If the baseline changes, check them again.
"""
import sqlite3
import sys

# module path (as in the config) -> list of (first line, last line)
TARGETS = {
    # check(), start_loan(), lend()
    "order/services.py": [(113, 156), (326, 384)],
    # as_text(), reader_label(), OrderQuerySet, Order.save() and the loan helpers
    "order/models.py": [(20, 40), (43, 64), (107, 164), (165, 253)],
    # IssueForm and LendForm (BR1 days limit)
    "order/forms.py": [(11, 36)],
}


def main(path):
    db = sqlite3.connect(path)
    rows = db.execute(
        "select job_id, module_path, start_pos_row from mutation_specs"
    ).fetchall()
    keep, drop = [], []
    for job_id, module_path, row in rows:
        ranges = TARGETS.get(module_path.replace("\\", "/"), [])
        inside = any(first <= row <= last for first, last in ranges)
        (keep if inside else drop).append(job_id)
    for job_id in drop:
        db.execute("delete from work_items where job_id = ?", (job_id,))
    db.commit()
    db.close()
    print(f"kept {len(keep)} mutants, removed {len(drop)}")


if __name__ == "__main__":
    main(sys.argv[1])
