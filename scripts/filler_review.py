"""Separate the historical #37 comparison from installed D2J service evidence."""

INSTALLED_CHECK = "d2j-accessories-installed"


def record_filler_scope(report, historical_check, *, include_history=False):
    """The baffle audit never certifies the installed filler, even when replaying #37."""
    report["installed_filler"] = {"status": "not_run", "check": INSTALLED_CHECK}
    print(f"Installed oil filler is checked separately by {INSTALLED_CHECK}.", flush=True)
    if include_history:
        print("HISTORICAL ONLY: replaying the superseded issue #37 filler fixture.", flush=True)
        report["historical_comparisons"] = {
            "issue37": {"applies_to_installed_model": False, "result": historical_check()}
        }
