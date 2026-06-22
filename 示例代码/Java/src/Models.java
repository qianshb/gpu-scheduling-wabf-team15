// 数据模型

class ServerSpec {
    int serverId;
    int gpuCount;
    int gpuMemory;
    int cpuCores;
    int memory;

    ServerSpec(int serverId, int gpuCount, int gpuMemory, int cpuCores, int memory) {
        this.serverId = serverId;
        this.gpuCount = gpuCount;
        this.gpuMemory = gpuMemory;
        this.cpuCores = cpuCores;
        this.memory = memory;
    }
}

class Job {
    int jobId;
    int releaseTime;
    int duration;
    int minGpu;
    int gpuMemory;
    int cpuCores;
    int memory;
    int weight;

    Job(int jobId, int releaseTime, int duration, int minGpu, int gpuMemory,
        int cpuCores, int memory, int weight) {
        this.jobId = jobId;
        this.releaseTime = releaseTime;
        this.duration = duration;
        this.minGpu = minGpu;
        this.gpuMemory = gpuMemory;
        this.cpuCores = cpuCores;
        this.memory = memory;
        this.weight = weight;
    }
}

class RunningJob {
    int jobId;
    int serverId;
    long finishTime;
    int gpuUsed;
    int cpuUsed;
    int memoryUsed;

    RunningJob(int jobId, int serverId, long finishTime, int gpuUsed, int cpuUsed, int memoryUsed) {
        this.jobId = jobId;
        this.serverId = serverId;
        this.finishTime = finishTime;
        this.gpuUsed = gpuUsed;
        this.cpuUsed = cpuUsed;
        this.memoryUsed = memoryUsed;
    }
}

class ScheduleRecord {
    int jobId;
    int serverId;
    long startTime;
    int gpuUsed;
    long finishTime;

    ScheduleRecord(int jobId, int serverId, long startTime, int gpuUsed, long finishTime) {
        this.jobId = jobId;
        this.serverId = serverId;
        this.startTime = startTime;
        this.gpuUsed = gpuUsed;
        this.finishTime = finishTime;
    }
}

class IntPair {
    int first;
    int second;

    IntPair(int first, int second) {
        this.first = first;
        this.second = second;
    }
}

class StartResult {
    boolean hasValue;
    ScheduleRecord record;
    RunningJob runningJob;

    StartResult() {
        this.hasValue = false;
    }

    StartResult(ScheduleRecord record, RunningJob runningJob) {
        this.hasValue = true;
        this.record = record;
        this.runningJob = runningJob;
    }
}
