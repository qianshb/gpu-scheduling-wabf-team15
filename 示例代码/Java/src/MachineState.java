import java.util.ArrayList;

class MachineState {
    ServerSpec spec;
    private int remainingGpu;
    private int remainingCpu;
    private int remainingMemory;
    private ArrayList<RunningJob> runningJobs;

    MachineState(ServerSpec server) {
        this.spec = server;
        this.remainingGpu = server.gpuCount;
        this.remainingCpu = server.cpuCores;
        this.remainingMemory = server.memory;
        this.runningJobs = new ArrayList<RunningJob>();
    }

    int requiredGpuCount(Job job) {
        int gpuForMemory = (job.gpuMemory + spec.gpuMemory - 1) / spec.gpuMemory;
        return Math.max(job.minGpu, gpuForMemory);
    }

    boolean canEverRun(Job job, int gpuUsed) {
        return gpuUsed <= spec.gpuCount &&
               job.cpuCores <= spec.cpuCores &&
               job.memory <= spec.memory;
    }

    boolean canStart(Job job, int gpuUsed) {
        return gpuUsed <= remainingGpu &&
               job.cpuCores <= remainingCpu &&
               job.memory <= remainingMemory;
    }

    StartResult startJob(Job job, long currentTime, int gpuUsed) {
        long finishTime = currentTime + job.duration;

        remainingGpu -= gpuUsed;
        remainingCpu -= job.cpuCores;
        remainingMemory -= job.memory;

        RunningJob runningJob = new RunningJob(
            job.jobId, spec.serverId, finishTime, gpuUsed, job.cpuCores, job.memory
        );
        runningJobs.add(runningJob);

        ScheduleRecord record = new ScheduleRecord(
            job.jobId, spec.serverId, currentTime, gpuUsed, finishTime
        );

        return new StartResult(record, runningJob);
    }

    void releaseJob(RunningJob runningJob) {
        remainingGpu += runningJob.gpuUsed;
        remainingCpu += runningJob.cpuUsed;
        remainingMemory += runningJob.memoryUsed;

        ArrayList<RunningJob> remaining = new ArrayList<RunningJob>();
        for (int i = 0; i < runningJobs.size(); ++i) {
            if (runningJobs.get(i).jobId != runningJob.jobId) {
                remaining.add(runningJobs.get(i));
            }
        }
        runningJobs = remaining;
    }
}
