from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source.grantdesk.config import load_config  # noqa: E402
from source.grantdesk.db import (  # noqa: E402
    get_conn,
    init_and_seed_db,
    simulate_reviewer_queues,
)


def main() -> None:
    cfg = load_config()
    cfg.report_dir.mkdir(parents=True, exist_ok=True)
    init_and_seed_db(cfg.db_path, n_seeded=cfg.seeded_count, reset=True)

    conn = get_conn(cfg.db_path)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM applications").fetchall()]
    finally:
        conn.close()

    sim = simulate_reviewer_queues(
        rows, hourly_capacity=cfg.hourly_capacity, sla_hours=cfg.sla_alert_hours
    )
    sla_alerts = [
        r
        for r in rows
        if r["status"] in {"ready_for_review", "needs_correction"}
        and r["age_hours"] > cfg.sla_alert_hours
    ]
    report = {
        "generated_at_utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "status": "VERIFIED_SEEDED_PRODUCT",
        "dataset_mode": "SEEDED_FAKE_APPLICATIONS",
        "human_interviews_conducted": 0,
        "zero_real_ids_or_marksheets": True,
        "seeded_cases": len(rows),
        "active_sla_alerts": len(sla_alerts),
        "queue_simulation_100": sim,
    }
    (cfg.report_dir / "benchmark.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    f = sim["fifo"]
    p = sim["priority"]
    md = "\n".join(
        [
            "# GrantDesk Reviewer Queue Simulation (`SEEDED_FAKE_APPLICATIONS`)",
            "",
            (
                "> **Privacy & Usability Note**: 100 fake applicant profiles & mock stubs only. "
                "**Zero real IDs/marksheets; 0 live human interviews conducted.**"
            ),
            "",
            "| Queue Policy | Cases | Mean Wait | Urgent Complete Wait | Urgent SLA Breach |",
            "|---|---:|---:|---:|---:|",
            (
                f"| `FIFO` | `{f['cases_replayed']}` | "
                f"`{f['overall_mean_wait_hours']:.2f}h` | "
                f"`{f['urgent_complete_mean_wait_hours']:.2f}h` | "
                f"`{f['urgent_sla_breach_rate']:.2%}` |"
            ),
            (
                f"| `Priority` | `{p['cases_replayed']}` | "
                f"`{p['overall_mean_wait_hours']:.2f}h` | "
                f"`{p['urgent_complete_mean_wait_hours']:.2f}h` | "
                f"`{p['urgent_sla_breach_rate']:.2%}` |"
            ),
            "",
        ]
    )
    (cfg.report_dir / "benchmark.md").write_text(md, encoding="utf-8")
    (cfg.report_dir / "data_card.md").write_text(
        "# GrantDesk Seeded Mock Profiles Data Card\n\n"
        "- **Mode**: `SEEDED_FAKE_APPLICATIONS` (`100` deterministic mock dossiers in SQLite)\n"
        "- **Privacy**: Zero real government IDs, SSNs, Aadhaar, or real academic transcripts.\n"
        "- **Usability**: `0` live human interviews conducted (`docs/usability_plan.md`).\n",
        encoding="utf-8",
    )
    print(
        f"GrantDesk initialized -> {len(rows)} fake applications | "
        f"Urgent Wait FIFO={f['urgent_complete_mean_wait_hours']}h vs "
        f"Priority={p['urgent_complete_mean_wait_hours']}h"
    )


if __name__ == "__main__":
    main()
