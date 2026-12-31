from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "default.yaml"


@dataclass(frozen=True)
class GrantDeskConfig:
    db_path: Path
    report_dir: Path
    seeded_count: int
    hourly_capacity: int
    sla_alert_hours: float
    forbidden_real_id_keys: tuple[str, ...]


def load_config(config_path: Path | None = None) -> GrantDeskConfig:
    cfg_path = config_path or DEFAULT_CONFIG_PATH
    data: dict[str, Any] = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    proj = data["project"]
    pol = data["policy"]
    return GrantDeskConfig(
        db_path=REPO_ROOT / proj["db_path"],
        report_dir=REPO_ROOT / proj["report_dir"],
        seeded_count=int(pol["seeded_cases_count"]),
        hourly_capacity=int(pol["hourly_reviewer_capacity"]),
        sla_alert_hours=float(pol["sla_alert_hours"]),
        forbidden_real_id_keys=tuple(pol["forbidden_real_id_keys"]),
    )
