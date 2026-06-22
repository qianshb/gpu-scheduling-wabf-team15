#ifndef GPU_SCHEDULING_SCHEDULER_H
#define GPU_SCHEDULING_SCHEDULER_H

#include <unordered_map>
#include <vector>

#include "machine_state.h"
#include "models.h"

struct FinishEvent {
    long long finish_time;
    int server_id;
    int job_id;
    RunningJob running_job;

    bool operator>(const FinishEvent &other) const {
        if (finish_time != other.finish_time) return finish_time > other.finish_time;
        if (server_id != other.server_id) return server_id > other.server_id;
        return job_id > other.job_id;
    }
};

struct PendingJob {
    Job job;
    int skip_count; // 被跳过的次数，用于饥饿预防

    PendingJob(Job j) : job(j), skip_count(0) {}
};

class WaBfScheduler {
public:
    WaBfScheduler(std::vector<ServerSpec> input_servers, std::vector<Job> input_jobs);
    std::vector<ScheduleRecord> schedule();

private:
    // 任务优先级排序键（用于pending队列）：
    // 1. weight/duration 降序（单位时间价值高优先）
    // 2. weight 降序
    // 3. duration 升序
    // 4. job_id 升序
    static bool pendingJobCmp(const PendingJob &a, const PendingJob &b);
    // 饥饿预防后重新排序：被跳过次数多的临时提权
    void resortPendingWithStarvation(std::vector<PendingJob> &pending);

    void buildFeasibleMachines();
    // 多资源Best-Fit打分：选GPU浪费最小 + CPU/内存最紧密的服务器
    // 返回 (machine_index, gpu_used)，若无可用返回 (-1, 0)
    std::pair<int, int> selectBestMachine(const Job &job) const;

    void releaseFinishedJobs(long long current_time,
                             std::vector<FinishEvent> &running_heap);
    void addNewJobs(long long current_time, int &next_job_index,
                    std::vector<PendingJob> &pending);
    bool tryStartHeadJob(PendingJob &pending_item, long long current_time,
                         std::unordered_map<int, ScheduleRecord> &records,
                         std::vector<FinishEvent> &running_heap);
    void doBackfilling(std::vector<PendingJob> &pending, long long current_time,
                       std::unordered_map<int, ScheduleRecord> &records,
                       std::vector<FinishEvent> &running_heap);
    long long nextEventTime(long long current_time, int next_job_index,
                            const std::vector<FinishEvent> &running_heap) const;

    std::vector<ServerSpec> servers;
    std::vector<Job> jobs_sorted;            // 按release_time排序
    std::vector<MachineState> machines;
    std::unordered_map<int, int> machine_index_by_id;
    // feasible_machines[job_id] = [(machine_index, gpu_used), ...]
    std::unordered_map<int, std::vector<std::pair<int, int>>> feasible_machines;

    static constexpr int STARVATION_THRESHOLD = 5;
};

#endif
