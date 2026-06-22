from __future__ import annotations

from src.models import Job, ServerSpec


def parse_instance(text: str) -> tuple[list[ServerSpec], list[Job]]:
    values = [int(value) for value in text.split()]
    if not values:
        return [], []

    cursor = 0
    server_count = values[cursor]
    job_count = values[cursor + 1]
    cursor += 2

    servers: list[ServerSpec] = []
    for server_id in range(1, server_count + 1):
        gpu_count, gpu_memory, cpu_cores, memory = values[cursor:cursor + 4]
        cursor += 4
        servers.append(
            ServerSpec(
                server_id=server_id,
                gpu_count=gpu_count,
                gpu_memory=gpu_memory,
                cpu_cores=cpu_cores,
                memory=memory,
            )
        )

    jobs: list[Job] = []
    for job_id in range(1, job_count + 1):
        release_time, duration, min_gpu, gpu_memory, cpu_cores, memory, weight = values[cursor:cursor + 7]
        cursor += 7
        jobs.append(
            Job(
                job_id=job_id,
                release_time=release_time,
                duration=duration,
                min_gpu=min_gpu,
                gpu_memory=gpu_memory,
                cpu_cores=cpu_cores,
                memory=memory,
                weight=weight,
            )
        )

    return servers, jobs
