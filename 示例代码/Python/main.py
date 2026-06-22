import sys

from src.output import format_schedule_records
from src.parser import parse_instance
from src.scheduler import GreedyScheduler


def main() -> None:
    text = sys.stdin.read()
    servers, jobs = parse_instance(text)

    scheduler = GreedyScheduler(servers, jobs)
    records = scheduler.schedule()

    output = format_schedule_records(records)
    if output:
        sys.stdout.write(output)
        sys.stdout.write("\n")


if __name__ == "__main__":
    main()
