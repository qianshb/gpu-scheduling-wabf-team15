import java.util.Comparator;

class FinishEvent {
    long finishTime;
    int serverId;
    int jobId;
    RunningJob runningJob;

    FinishEvent(long finishTime, int serverId, int jobId, RunningJob runningJob) {
        this.finishTime = finishTime;
        this.serverId = serverId;
        this.jobId = jobId;
        this.runningJob = runningJob;
    }
}

class FinishEventComparator implements Comparator<FinishEvent> {
    public int compare(FinishEvent a, FinishEvent b) {
        if (a.finishTime != b.finishTime) return Long.compare(a.finishTime, b.finishTime);
        if (a.serverId != b.serverId) return Integer.compare(a.serverId, b.serverId);
        return Integer.compare(a.jobId, b.jobId);
    }
}
