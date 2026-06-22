import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedList;
import java.util.PriorityQueue;

class ServerByIdComparator implements Comparator<ServerSpec> {
    public int compare(ServerSpec a, ServerSpec b) {
        return Integer.compare(a.serverId, b.serverId);
    }
}

class JobByReleaseComparator implements Comparator<Job> {
    public int compare(Job a, Job b) {
        if (a.releaseTime != b.releaseTime) return Integer.compare(a.releaseTime, b.releaseTime);
        if (a.duration != b.duration) return Integer.compare(a.duration, b.duration);
        return Integer.compare(a.jobId, b.jobId);
    }
}

class GreedyScheduler {
    private ArrayList<ServerSpec> servers;
    private ArrayList<Job> jobs;
    private ArrayList<MachineState> machines;
    private HashMap<Integer, Integer> machineIndexById;
    private HashMap<Integer, ArrayList<IntPair>> feasibleMachines;

    GreedyScheduler(ArrayList<ServerSpec> servers, ArrayList<Job> jobs) {
        this.servers = servers;
        this.jobs = jobs;

        Collections.sort(this.servers, new ServerByIdComparator());
        Collections.sort(this.jobs, new JobByReleaseComparator());

        machines = new ArrayList<MachineState>();
        for (ServerSpec server : this.servers) {
            machines.add(new MachineState(server));
        }

        machineIndexById = new HashMap<Integer, Integer>();
        for (int index = 0; index < machines.size(); ++index) {
            machineIndexById.put(machines.get(index).spec.serverId, index);
        }

        buildFeasibleMachines();
    }

    ArrayList<ScheduleRecord> schedule() {
        if (jobs.isEmpty()) {
            return new ArrayList<ScheduleRecord>();
        }

        long currentTime = jobs.get(0).releaseTime;
        int nextJobIndex = 0;
        LinkedList<Job> pendingJobs = new LinkedList<Job>();
        HashMap<Integer, ScheduleRecord> records = new HashMap<Integer, ScheduleRecord>();
        PriorityQueue<FinishEvent> runningHeap = new PriorityQueue<FinishEvent>(new FinishEventComparator());

        while (records.size() < jobs.size()) {
            releaseFinishedJobs(currentTime, runningHeap);

            while (nextJobIndex < jobs.size() &&
                   jobs.get(nextJobIndex).releaseTime <= currentTime) {
                pendingJobs.add(jobs.get(nextJobIndex));
                ++nextJobIndex;
            }

            tryStartPendingJobs(pendingJobs, currentTime, records, runningHeap);

            if (records.size() == jobs.size()) {
                break;
            }

            currentTime = nextEventTime(currentTime, nextJobIndex, runningHeap);
        }

        ArrayList<ScheduleRecord> orderedRecords = new ArrayList<ScheduleRecord>();
        for (int jobId = 1; jobId <= jobs.size(); ++jobId) {
            orderedRecords.add(records.get(jobId));
        }
        return orderedRecords;
    }

    private void buildFeasibleMachines() {
        feasibleMachines = new HashMap<Integer, ArrayList<IntPair>>();

        for (Job job : jobs) {
            ArrayList<IntPair> entries = new ArrayList<IntPair>();

            for (int index = 0; index < machines.size(); ++index) {
                int gpuUsed = machines.get(index).requiredGpuCount(job);
                if (machines.get(index).canEverRun(job, gpuUsed)) {
                    entries.add(new IntPair(index, gpuUsed));
                }
            }

            if (entries.isEmpty()) {
                throw new RuntimeException("A job cannot run on any server.");
            }

            feasibleMachines.put(job.jobId, entries);
        }
    }

    private void releaseFinishedJobs(long currentTime, PriorityQueue<FinishEvent> runningHeap) {
        while (!runningHeap.isEmpty() && runningHeap.peek().finishTime <= currentTime) {
            FinishEvent event = runningHeap.poll();
            int machineIndex = machineIndexById.get(event.serverId);
            machines.get(machineIndex).releaseJob(event.runningJob);
        }
    }

    private void tryStartPendingJobs(
        LinkedList<Job> pendingJobs,
        long currentTime,
        HashMap<Integer, ScheduleRecord> records,
        PriorityQueue<FinishEvent> runningHeap
    ) {
        while (!pendingJobs.isEmpty()) {
            Job job = pendingJobs.peek();
            StartResult started = tryStartOneJob(job, currentTime);
            if (!started.hasValue) {
                break;
            }

            pendingJobs.poll();
            records.put(job.jobId, started.record);
            runningHeap.add(new FinishEvent(
                started.runningJob.finishTime,
                started.runningJob.serverId,
                started.runningJob.jobId,
                started.runningJob
            ));
        }
    }

    private StartResult tryStartOneJob(Job job, long currentTime) {
        ArrayList<IntPair> entries = feasibleMachines.get(job.jobId);
        for (int idx = 0; idx < entries.size(); ++idx) {
            IntPair entry = entries.get(idx);
            int machineIndex = entry.first;
            int gpuUsed = entry.second;
            if (machines.get(machineIndex).canStart(job, gpuUsed)) {
                return machines.get(machineIndex).startJob(job, currentTime, gpuUsed);
            }
        }
        return new StartResult();
    }

    private long nextEventTime(
        long currentTime,
        int nextJobIndex,
        PriorityQueue<FinishEvent> runningHeap
    ) {
        ArrayList<Long> candidates = new ArrayList<Long>();

        if (nextJobIndex < jobs.size()) {
            candidates.add((long) jobs.get(nextJobIndex).releaseTime);
        }
        if (!runningHeap.isEmpty()) {
            candidates.add(runningHeap.peek().finishTime);
        }

        long nextTime = -1;
        for (long candidate : candidates) {
            if (candidate <= currentTime) {
                continue;
            }
            if (nextTime == -1 || candidate < nextTime) {
                nextTime = candidate;
            }
        }

        if (nextTime == -1) {
            throw new RuntimeException("No future event exists.");
        }

        return nextTime;
    }
}
