from __future__ import annotations

from src.models import ScheduleRecord


def format_schedule_records(records: list[ScheduleRecord]) -> str:
    ordered_records = sorted(records, key=lambda item: item.job_id)
    return "\n".join(
        f"{record.job_id} {record.server_id} {record.start_time} {record.gpu_used} {record.finish_time}"
        for record in ordered_records
    )
