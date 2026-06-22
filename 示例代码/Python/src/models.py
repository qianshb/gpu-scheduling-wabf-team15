from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ServerSpec:
    server_id: int
    gpu_count: int
    gpu_memory: int
    cpu_cores: int
    memory: int


@dataclass(frozen=True)
class Job:
    job_id: int
    release_time: int
    duration: int
    min_gpu: int
    gpu_memory: int
    cpu_cores: int
    memory: int
    weight: int


@dataclass(frozen=True)
class RunningJob:
    job_id: int
    server_id: int
    finish_time: int
    gpu_used: int
    cpu_used: int
    memory_used: int


@dataclass(frozen=True)
class ScheduleRecord:
    job_id: int
    server_id: int
    start_time: int
    gpu_used: int
    finish_time: int
