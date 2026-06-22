from __future__ import annotations

from src.models import Job, RunningJob, ScheduleRecord, ServerSpec


class MachineState:
    def __init__(self, spec: ServerSpec) -> None:
        self.spec = spec
        self.remaining_gpu = spec.gpu_count
        self.remaining_cpu = spec.cpu_cores
        self.remaining_memory = spec.memory
        self.running_jobs: list[RunningJob] = []

    def release_finished_jobs(self, current_time: int) -> None:
        still_running: list[RunningJob] = []

        for running_job in self.running_jobs:
            if running_job.finish_time <= current_time:
                self.remaining_gpu += running_job.gpu_used
                self.remaining_cpu += running_job.cpu_used
                self.remaining_memory += running_job.memory_used
            else:
                still_running.append(running_job)

        self.running_jobs = still_running

    def release_job(self, running_job: RunningJob) -> None:
        self.remaining_gpu += running_job.gpu_used
        self.remaining_cpu += running_job.cpu_used
        self.remaining_memory += running_job.memory_used
        self.running_jobs = [
            job for job in self.running_jobs if job.job_id != running_job.job_id
        ]

    def required_gpu_count(self, job: Job) -> int:
        gpu_for_memory = (job.gpu_memory + self.spec.gpu_memory - 1) // self.spec.gpu_memory
        return max(job.min_gpu, gpu_for_memory)

    def can_start(self, job: Job, gpu_used: int | None = None) -> bool:
        if gpu_used is None:
            gpu_used = self.required_gpu_count(job)
        return (
            gpu_used <= self.remaining_gpu
            and job.cpu_cores <= self.remaining_cpu
            and job.memory <= self.remaining_memory
        )

    def can_ever_run(self, job: Job) -> bool:
        gpu_used = self.required_gpu_count(job)
        return (
            gpu_used <= self.spec.gpu_count
            and job.cpu_cores <= self.spec.cpu_cores
            and job.memory <= self.spec.memory
        )

    def start_job(
        self,
        job: Job,
        current_time: int,
        gpu_used: int | None = None,
    ) -> tuple[ScheduleRecord, RunningJob]:
        if gpu_used is None:
            gpu_used = self.required_gpu_count(job)
        finish_time = current_time + job.duration

        self.remaining_gpu -= gpu_used
        self.remaining_cpu -= job.cpu_cores
        self.remaining_memory -= job.memory
        running_job = RunningJob(
            job_id=job.job_id,
            server_id=self.spec.server_id,
            finish_time=finish_time,
            gpu_used=gpu_used,
            cpu_used=job.cpu_cores,
            memory_used=job.memory,
        )
        self.running_jobs.append(running_job)

        return (
            ScheduleRecord(
                job_id=job.job_id,
                server_id=self.spec.server_id,
                start_time=current_time,
                gpu_used=gpu_used,
                finish_time=finish_time,
            ),
            running_job,
        )

    def next_finish_time(self) -> int | None:
        if not self.running_jobs:
            return None
        return min(running_job.finish_time for running_job in self.running_jobs)
