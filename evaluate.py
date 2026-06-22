"""
GPU调度算法评估脚本 - 优化版
"""
import os, subprocess, sys, time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\数据集"
OURS_EXE = os.path.join(SCRIPT_DIR, "main.exe")
GREEDY_EXE = os.path.join(SCRIPT_DIR, "greedy_baseline.exe")


def parse_input(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        vals = list(map(int, f.read().split()))
    if not vals: return [], []
    cursor = 0
    m, n = vals[cursor], vals[cursor + 1]; cursor += 2
    servers = []
    for sid in range(1, m + 1):
        gpc, gmem, cc, mem = vals[cursor:cursor + 4]; cursor += 4
        servers.append({'id': sid, 'gpu_count': gpc, 'gpu_memory': gmem, 'cpu_cores': cc, 'memory': mem})
    jobs = []
    for jid in range(1, n + 1):
        rt, dur, mg, gmem, cc, mem, w = vals[cursor:cursor + 7]; cursor += 7
        jobs.append({'id': jid, 'release_time': rt, 'duration': dur, 'min_gpu': mg,
                     'gpu_memory': gmem, 'cpu_cores': cc, 'memory': mem, 'weight': w})
    return servers, jobs


def parse_output(text):
    records = {}
    for line in text.strip().split('\n'):
        if not line.strip(): continue
        parts = line.strip().split()
        if len(parts) != 5: continue
        jid, sid, st, gu, ft = map(int, parts)
        records[jid] = {'job_id': jid, 'server_id': sid, 'start_time': st, 'gpu_used': gu, 'finish_time': ft}
    return records


def quick_validate(records, servers, jobs):
    if len(records) != len(jobs):
        return False, f"records={len(records)} != jobs={len(jobs)}"
    for j in jobs:
        jid = j['id']
        if jid not in records: return False, f"missing job {jid}"
        rec = records[jid]
        svr = servers[rec['server_id'] - 1]
        if rec['start_time'] < j['release_time']: return False, "start<release"
        if rec['finish_time'] != rec['start_time'] + j['duration']: return False, "finish mismatch"
        if rec['gpu_used'] < j['min_gpu']: return False, "gpu_used<min"
        if rec['gpu_used'] > svr['gpu_count']: return False, "gpu_used>server"
        if rec['gpu_used'] * svr['gpu_memory'] < j['gpu_memory']: return False, "gpu_mem"
        if j['cpu_cores'] > svr['cpu_cores']: return False, "cpu>server"
        if j['memory'] > svr['memory']: return False, "mem>server"
    return True, "OK"


def evaluate(records, servers, jobs):
    """增量事件扫描计算三个指标"""
    sj = {j['id']: j for j in jobs}
    ss = {s['id']: s for s in servers}

    # 构建事件列表: (time, delta_gpu_mem, delta_gpu_count, delta_cpu, delta_mem, server_id)
    events = []
    for r in records.values():
        j = sj[r['job_id']]
        s = ss[r['server_id']]
        gpu_mem = j['gpu_memory']
        gpu_cnt = r['gpu_used']
        cpu = j['cpu_cores']
        mem = j['memory']
        events.append((r['start_time'], +gpu_mem, +gpu_cnt, +cpu, +mem, r['server_id']))
        events.append((r['finish_time'], -gpu_mem, -gpu_cnt, -cpu, -mem, r['server_id']))
    events.sort()

    # 加权等待时间
    total_w = sum(j['weight'] for j in jobs)
    total_wait = sum(j['weight'] * (records[j['id']]['start_time'] - j['release_time']) for j in jobs)
    avg_wait = total_wait / total_w if total_w > 0 else 0

    # 并发资源状态
    svr_gpu_mem = {s['id']: 0 for s in servers}
    svr_gpu_cnt = {s['id']: 0 for s in servers}
    svr_cpu = {s['id']: 0 for s in servers}
    svr_mem = {s['id']: 0 for s in servers}

    total_gpu_idle = 0.0
    total_time_units = 0
    prev_time = events[0][0]
    makespan = max(r['finish_time'] for r in records.values())

    for evt in events:
        t = evt[0]
        if t > prev_time:
            duration = t - prev_time
            idle = sum(
                s['gpu_count'] * s['gpu_memory'] - svr_gpu_mem[s['id']]
                for s in servers
            )
            total_gpu_idle += idle * duration
            total_time_units += duration
            prev_time = t
        # 应用事件
        _, dmem, dgpu, dcpu, dmem2, sid = evt
        svr_gpu_mem[sid] += dmem
        svr_gpu_cnt[sid] += dgpu
        svr_cpu[sid] += dcpu
        svr_mem[sid] += dmem2

    avg_gpu_idle = total_gpu_idle / (total_time_units * len(servers)) if total_time_units > 0 else 0

    return avg_wait, avg_gpu_idle, makespan


def run_exe(exe_path, input_path):
    try:
        with open(input_path, 'r', encoding='utf-8') as fin:
            result = subprocess.run(
                [exe_path],
                stdin=fin, capture_output=True, text=True, timeout=60,
                cwd=os.path.dirname(exe_path)
            )
        return result.stdout
    except: return None


def main():
    print("=" * 80)
    print("GPU调度算法评估 - WABF-BF vs Greedy Baseline")
    print("=" * 80)

    ours_paired = []
    greedy_paired = []
    failures = []

    t0 = time.time()
    for i in range(1, 101):
        case_name = f"case{i:03d}.in"
        input_path = os.path.join(INPUT_DIR, case_name)
        servers, jobs = parse_input(input_path)
        out_ours = run_exe(OURS_EXE, input_path)
        out_greedy = run_exe(GREEDY_EXE, input_path)
        if out_ours is None or out_greedy is None:
            failures.append(f"{case_name}: 超时")
            continue
        rec_o = parse_output(out_ours)
        rec_g = parse_output(out_greedy)
        vo, mo = quick_validate(rec_o, servers, jobs)
        vg, mg = quick_validate(rec_g, servers, jobs)
        if not vo or not vg:
            if not vo: failures.append(f"{case_name}: WABF {mo}")
            if not vg: failures.append(f"{case_name}: Greedy {mg}")
            continue
        ours_paired.append(evaluate(rec_o, servers, jobs))
        greedy_paired.append(evaluate(rec_g, servers, jobs))
        if i % 20 == 0:
            print(f"  已处理 {i}/100 个用例... ({time.time()-t0:.1f}s)")

    print(f"\n总耗时: {time.time()-t0:.1f}s")
    print(f"有效配对用例数: {len(ours_paired)}")
    if failures:
        print(f"验证失败 ({len(failures)}个):")
        for f in failures[:10]: print(f"  [FAIL] {f}")
        if len(failures) > 10: print(f"  ... 共{len(failures)}个")

    if not ours_paired:
        print("没有有效数据")
        return

    def avg(lst, idx):
        return sum(x[idx] for x in lst) / len(lst)

    w_o, w_g = avg(ours_paired, 0), avg(greedy_paired, 0)
    g_o, g_g = avg(ours_paired, 1), avg(greedy_paired, 1)
    m_o, m_g = avg(ours_paired, 2), avg(greedy_paired, 2)

    print("\n" + "=" * 80)
    print("指标对比 (平均值):")
    print("=" * 80)
    print(f"{'指标':<25} {'WABF-BF':>12} {'Greedy':>12} {'提升':>10}")
    print("-" * 60)
    imp_w = (w_g - w_o) / w_g * 100 if w_g > 0 else 0
    imp_g = (g_g - g_o) / g_g * 100 if g_g > 0 else 0
    imp_m = (m_g - m_o) / m_g * 100 if m_g > 0 else 0
    print(f"{'加权等待时间':<25} {w_o:>12.2f} {w_g:>12.2f} {imp_w:>9.1f}%")
    print(f"{'GPU显存空闲(GB)':<25} {g_o:>12.2f} {g_g:>12.2f} {imp_g:>9.1f}%")
    print(f"{'Makespan':<25} {m_o:>12.2f} {m_g:>12.2f} {imp_m:>9.1f}%")

    tiers = [("简单(001-020)", 0, 20), ("中等(021-060)", 20, 60),
             ("困难(061-090)", 60, 90), ("极端(091-100)", 90, 100)]
    for name, idx in [("加权等待时间", 0), ("GPU显存空闲(GB)", 1), ("Makespan", 2)]:
        print(f"\n分档对比 - {name}:")
        print("-" * 60)
        for tn, s, e in tiers:
            if e > len(ours_paired): break
            to = ours_paired[s:e]
            tg = greedy_paired[s:e]
            if not to: continue
            ao = avg(to, idx)
            ag = avg(tg, idx)
            imp = (ag - ao) / ag * 100 if ag > 0 else 0
            print(f"  {tn:<20} WABF: {ao:>10.2f}  Greedy: {ag:>10.2f}  提升: {imp:>6.1f}%")


if __name__ == "__main__":
    main()
