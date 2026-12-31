# check: the checks

    make check         the quick tier (a few minutes)
    make check-full    everything (hours)
    python3 check/run.py quick|full [NAME...]   the same, or only the named checks

Each check prints PASS or FAIL in a table; the run exits non-zero if any fails. Logs are in `build/check/NAME.log`. The
list, with what each check proves, is the `CHECKS` table in `run.py`.
