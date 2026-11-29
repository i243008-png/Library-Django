"""Make the surviving mutants of a finished Cosmic Ray session pending again.

Use it after you have written new tests to kill survivors:
    python rerun_survivors.py /tmp/services.sqlite
    cosmic-ray exec <config.toml> /tmp/services.sqlite     # runs only those mutants
    cr-rate /tmp/services.sqlite                           # score for the whole session

Mutants that were already killed stay killed, so only the survivors run again.
"""
import sqlite3
import sys


def main(path):
    db = sqlite3.connect(path)
    count = db.execute(
        "select count(*) from work_results where test_outcome = 'SURVIVED'"
    ).fetchone()[0]
    db.execute("delete from work_results where test_outcome = 'SURVIVED'")
    db.commit()
    db.close()
    print(f"{count} surviving mutants are pending again")


if __name__ == "__main__":
    main(sys.argv[1])
