#include "scheduler.h"

#include <algorithm>
#include <cmath>
#include <queue>
#include <stdexcept>

using namespace std;

// ---- 任务排序 ----
// 主键: weight/duration 降序（单位时间价值高优先）
// 次键: weight 降序 -> duration 升序 -> job_id 升序
bool WaBfScheduler::pendingJobCmp(const PendingJob &a, const PendingJob &b) {
    long long a_val = (long long)a.job.weight * 10000 / max(1, a.job.duration);
    long long b_val = (long long)b.job.weight * 10000 / max(1, b.job.duration);
    if (a_val != b_val) return a_val > b_val;
    if (a.job.weight != b.job.weight) return a.job.weight > b.job.weight;
    if (a.job.duration != b.job.duration) return a.job.duration < b.job.duration;
    return a.job.job_id < b.job.job_id;
}

// ---- 构造函数 ----
WaBfScheduler::WaBfScheduler(vector<ServerSpec> input_servers, vector<Job> input_jobs)
    : servers(move(input_servers)), jobs_sorted(move(input_jobs)) {
    sort(servers.begin(), servers.end(),
         [](const ServerSpec &a, const ServerSpec &b) { return a.server_id < b.server_id; });
    sort(jobs_sorted.begin(), jobs_sorted.end(),
         [](const Job &a, const Job &b) {
             if (a.release_time != b.release_time) return a.release_time < b.release_time;
             return a.job_id < b.job_id;
         });

    for (const auto &server : servers) {
        machines.emplace_back(server);
    }
    for (int i = 0; i < (int)machines.size(); ++i) {
        machine_index_by_id[machines[i].spec.server_id] = i;
    }

    buildFeasibleMachines();
}

// ---- 预计算每任务可行机器列表 ----
void WaBfScheduler::buildFeasibleMachines() {
    for (const auto &job : jobs_sorted) {
        vector<pair<int, int>> entries;
        for (int i = 0; i < (int)machines.size(); ++i) {
            int gpu_used = machines[i].requiredGpuCount(job);
            if (machines[i].canEverRun(job, gpu_used)) {
                entries.push_back({i, gpu_used});
            }
        }
        if (entries.empty()) {
            throw runtime_error("A job cannot run on any server.");
        }
        // 预排序：按多资源best-fit score升序，调度时直接遍历即可
        feasible_machines[job.job_id] = entries;
    }
}

// ---- 多资源Best-Fit服务器选择 ----
// 综合GPU显存浪费 + CPU/内存紧密度，返回 (best_index, gpu_used)
pair<int, int> WaBfScheduler::selectBestMachine(const Job &job) const {
    const auto &entries = feasible_machines.at(job.job_id);
    int best_idx = -1;
    int best_gpu = 0;
    long long best_score = 1LL << 60;

    for (const auto &[mi, gpu_used] : entries) {
        const auto &m = machines[mi];
        if (!m.canStart(job, gpu_used)) continue;

        // GPU显存浪费度
        long long gpu_waste = (long long)gpu_used * m.spec.gpu_memory - job.gpu_memory;

        // CPU/内存紧密度: 资源利用率越高越好, 即剩余率越低越好
        int cpu_left = m.remaining_cpu - job.cpu_cores;
        int mem_left = m.remaining_memory - job.memory;

        // 分数: 越小越好
        long long score = gpu_waste * 1000LL
            + cpu_left * 1000LL / max(1, m.spec.cpu_cores)
            + mem_left * 1000LL / max(1, m.spec.memory);

        if (score < best_score) {
            best_score = score;
            best_idx = mi;
            best_gpu = gpu_used;
        }
    }
    return {best_idx, best_gpu};
}

// ---- 主调度循环 ----
vector<ScheduleRecord> WaBfScheduler::schedule() {
    if (jobs_sorted.empty()) return {};

    long long current_time = jobs_sorted.front().release_time;
    int next_job_index = 0;
    vector<PendingJob> pending;
    unordered_map<int, ScheduleRecord> records;
    // 用小根堆维护正在运行的任务（finish_time最小在顶）
    vector<FinishEvent> running_heap;

    while ((int)records.size() < (int)jobs_sorted.size()) {
        // 1. 释放已完成的任务
        releaseFinishedJobs(current_time, running_heap);

        // 2. 将已到达的任务加入pending队列
        addNewJobs(current_time, next_job_index, pending);

        // 3. 按优先级排序pending队列
        sort(pending.begin(), pending.end(), pendingJobCmp);

        // 4. 饥饿预防：重新排序（被跳过次数多的提权）
        resortPendingWithStarvation(pending);

        // 5. 尝试调度pending队列中的任务
        while (!pending.empty()) {
            // 尝试启动队首任务
            if (tryStartHeadJob(pending[0], current_time, records, running_heap)) {
                pending.erase(pending.begin());
            } else {
                // 队首无法调度 -> Backfilling
                doBackfilling(pending, current_time, records, running_heap);
                break;
            }
        }

        if ((int)records.size() == (int)jobs_sorted.size()) break;

        // 6. 推进时间
        current_time = nextEventTime(current_time, next_job_index, running_heap);
    }

    // 整理结果
    vector<ScheduleRecord> ordered;
    ordered.reserve(records.size());
    for (int job_id = 1; job_id <= (int)jobs_sorted.size(); ++job_id) {
        ordered.push_back(records.at(job_id));
    }
    return ordered;
}

// ---- 释放已完成任务 ----
void WaBfScheduler::releaseFinishedJobs(long long current_time,
                                          vector<FinishEvent> &running_heap) {
    // running_heap 是 vector 模拟的小根堆，按finish_time排序
    while (!running_heap.empty() && running_heap.front().finish_time <= current_time) {
        FinishEvent ev = running_heap.front();
        pop_heap(running_heap.begin(), running_heap.end(), greater<FinishEvent>());
        running_heap.pop_back();

        int mi = machine_index_by_id.at(ev.server_id);
        machines[mi].releaseJob(ev.running_job);
    }
}

// ---- 添加已到达的任务 ----
void WaBfScheduler::addNewJobs(long long current_time, int &next_job_index,
                                 vector<PendingJob> &pending) {
    while (next_job_index < (int)jobs_sorted.size()
           && jobs_sorted[next_job_index].release_time <= current_time) {
        pending.push_back(PendingJob(jobs_sorted[next_job_index]));
        ++next_job_index;
    }
}

// ---- 饥饿预防 ----
void WaBfScheduler::resortPendingWithStarvation(vector<PendingJob> &pending) {
    for (auto &pj : pending) {
        if (pj.skip_count >= STARVATION_THRESHOLD) {
            // 被跳过太多，临时提升权重到INT_MAX级别
            pj.job.weight = 1000000;
            pj.skip_count = 0; // 重置
        }
    }
    sort(pending.begin(), pending.end(), pendingJobCmp);
}

// ---- 尝试启动队首任务 ----
bool WaBfScheduler::tryStartHeadJob(PendingJob &pending_item, long long current_time,
                                      unordered_map<int, ScheduleRecord> &records,
                                      vector<FinishEvent> &running_heap) {
    auto [best_mi, best_gpu] = selectBestMachine(pending_item.job);
    if (best_mi < 0) {
        pending_item.skip_count++;
        return false;
    }

    auto [record, running] = machines[best_mi].startJob(pending_item.job, current_time, best_gpu);
    records[pending_item.job.job_id] = record;

    FinishEvent ev{running.finish_time, running.server_id, running.job_id, running};
    running_heap.push_back(ev);
    push_heap(running_heap.begin(), running_heap.end(), greater<FinishEvent>());
    return true;
}

// ---- Backfilling ----
void WaBfScheduler::doBackfilling(vector<PendingJob> &pending, long long current_time,
                                    unordered_map<int, ScheduleRecord> &records,
                                    vector<FinishEvent> &running_heap) {
    // 从队尾往前扫描（短任务优先被backfill），尽量启动能跑的任务
    // 但要跳过队首（index 0），它已确认无法启动
    for (int i = (int)pending.size() - 1; i >= 1; --i) {
        // Backfill 条件：只启动短任务，避免长时间阻塞队首
        if (pending[i].job.duration > pending[0].job.duration * 2) {
            pending[i].skip_count++;
            continue;
        }

        auto [best_mi, best_gpu] = selectBestMachine(pending[i].job);
        if (best_mi < 0) { pending[i].skip_count++; continue; }

        auto [record, running] = machines[best_mi].startJob(pending[i].job, current_time, best_gpu);
        records[pending[i].job.job_id] = record;

        FinishEvent ev{running.finish_time, running.server_id, running.job_id, running};
        running_heap.push_back(ev);
        push_heap(running_heap.begin(), running_heap.end(), greater<FinishEvent>());

        pending.erase(pending.begin() + i);
    }
}

// ---- 推进时间 ----
long long WaBfScheduler::nextEventTime(long long current_time, int next_job_index,
                                         const vector<FinishEvent> &running_heap) const {
    vector<long long> candidates;
    if (next_job_index < (int)jobs_sorted.size()) {
        candidates.push_back(jobs_sorted[next_job_index].release_time);
    }
    if (!running_heap.empty()) {
        candidates.push_back(running_heap.front().finish_time);
    }

    long long best = -1;
    for (long long t : candidates) {
        if (t <= current_time) continue;
        if (best == -1 || t < best) best = t;
    }
    if (best == -1) throw runtime_error("No future event exists.");
    return best;
}
