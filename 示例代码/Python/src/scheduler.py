from __future__ import annotations

import heapq
from collections import deque

from src.machine_state import MachineState
from src.models import Job, RunningJob, ScheduleRecord, ServerSpec


class GreedyScheduler:
    def __init__(self, servers: list[ServerSpec], jobs: list[Job]) -> None:
        self.machines = [MachineState(server) for server in sorted(servers, key=lambda item: item.server_id)]
        self.machines_by_id = {machine.spec.server_id: machine for machine in self.machines}
        self.jobs = sorted(jobs, key=lambda item: (item.release_time, item.duration, item.job_id))
        self.feasible_machines = self._build_feasible_machines()

    def schedule(self) -> list[ScheduleRecord]:
        if not self.jobs:
            return []

        current_time = self.jobs[0].release_time
        next_job_index = 0
        records: dict[int, ScheduleRecord] = {}
        running_heap: list[tuple[int, int, int, RunningJob]] = []
        pending_jobs: deque[Job] = deque()

        while len(records) < len(self.jobs):
            self._release_finished_jobs(current_time, running_heap)

            while next_job_index < len(self.jobs) and self.jobs[next_job_index].release_time <= current_time:
                pending_jobs.append(self.jobs[next_job_index])
                next_job_index += 1

            self._try_start_pending_jobs(
                pending_jobs,
                current_time,
                records,
                running_heap,
            )

            if len(records) == len(self.jobs):
                break

            current_time = self._next_event_time(current_time, next_job_index, running_heap)

        return [records[job_id] for job_id in sorted(records)]

    @staticmethod
    def _job_key(job: Job) -> tuple[int, int, int]:
        return job.release_time, job.duration, job.job_id

    def _build_feasible_machines(self) -> dict[int, list[tuple[int, int]]]:
        feasible_machines: dict[int, list[tuple[int, int]]] = {}

        for job in self.jobs:
            entries: list[tuple[int, int]] = []
            for index, machine in enumerate(self.machines):
                gpu_used = machine.required_gpu_count(job)
                if (
                    gpu_used <= machine.spec.gpu_count
                    and job.cpu_cores <= machine.spec.cpu_cores
                    and job.memory <= machine.spec.memory
                ):
                    entries.append((index, gpu_used))

            if not entries:
                raise RuntimeError(f"Job {job.job_id} cannot run on any server.")
            feasible_machines[job.job_id] = entries

        return feasible_machines

    def _release_finished_jobs(
        self,
        current_time: int,
        running_heap: list[tuple[int, int, int, RunningJob]],
    ) -> None:
        while running_heap and running_heap[0][0] <= current_time:
            _, server_id, _, running_job = heapq.heappop(running_heap)
            self.machines_by_id[server_id].release_job(running_job)

    def _try_start_pending_jobs(
        self,
        pending_jobs: deque[Job],
        current_time: int,
        records: dict[int, ScheduleRecord],
        running_heap: list[tuple[int, int, int, RunningJob]],
    ) -> None:
        while pending_jobs:
            job = pending_jobs[0]
            record = self._try_start_one_job(job, current_time)
            if record is None:
                break

            pending_jobs.popleft()
            schedule_record, running_job = record
            records[job.job_id] = schedule_record
            heapq.heappush(
                running_heap,
                (
                    running_job.finish_time,
                    running_job.server_id,
                    running_job.job_id,
                    running_job,
                ),
            )

    def _try_start_one_job(self, job: Job, current_time: int) -> tuple[ScheduleRecord, RunningJob] | None:
        for machine_index, gpu_used in self.feasible_machines[job.job_id]:
            machine = self.machines[machine_index]
            if machine.can_start(job, gpu_used):
                return machine.start_job(job, current_time, gpu_used)
        return None

    def _next_event_time(
        self,
        current_time: int,
        next_job_index: int,
        running_heap: list[tuple[int, int, int, RunningJob]],
    ) -> int:
        candidates: list[int] = []

        if next_job_index < len(self.jobs):
            candidates.append(self.jobs[next_job_index].release_time)

        if running_heap:
            candidates.append(running_heap[0][0])

        future_candidates = [time for time in candidates if time > current_time]
        if not future_candidates:
            raise RuntimeError("No future event exists; the remaining jobs may be infeasible.")

        return min(future_candidates)
