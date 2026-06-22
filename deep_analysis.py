"""深度分析：逐用例对比，并发约束全量验证"""
import os, subprocess, time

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


def full_validate(records, servers, jobs):
    """全量校验包括并发约束（增量事件扫描）"""
    if len(records) != len(jobs):
        return False, "record count mismatch"
    
    sj = {j['id']: j for j in jobs}
    ss = {s['id']: s for s in servers}
    
    for j in jobs:
        jid = j['id']
        if jid not in records: return False, f"missing job {jid}"
        rec = records[jid]
        svr = servers[rec['server_id'] - 1]
        if rec['start_time'] < j['release_time']: return False, f"job{jid} start<release"
        if rec['finish_time'] != rec['start_time'] + j['duration']: return False, f"job{jid} finish"
        if rec['gpu_used'] < j['min_gpu']: return False, f"job{jid} gpu_used<min"
        if rec['gpu_used'] > svr['gpu_count']: return False, f"job{jid} gpu>server"
        if rec['gpu_used'] * svr['gpu_memory'] < j['gpu_memory']: return False, f"job{jid} gpu_mem"
        if j['cpu_cores'] > svr['cpu_cores']: return False, f"job{jid} cpu>server"
        if j['memory'] > svr['memory']: return False, f"job{jid} mem>server"
    
    # 并发约束：增量事件扫描
    events = []
    for r in records.values():
        j = sj[r['job_id']]
        events.append((r['start_time'], +r['gpu_used'], +j['cpu_cores'], +j['memory'], r['server_id']))
        events.append((r['finish_time'], -r['gpu_used'], -j['cpu_cores'], -j['memory'], r['server_id']))
    events.sort()
    
    svr_gpu = {s['id']: 0 for s in servers}
    svr_cpu = {s['id']: 0 for s in servers}
    svr_mem = {s['id']: 0 for s in servers}
    
    for evt in events:
        _, dgpu, dcpu, dmem, sid = evt
        svr_gpu[sid] += dgpu
        svr_cpu[sid] += dcpu
        svr_mem[sid] += dmem
        s = ss[sid]
        if svr_gpu[sid] > s['gpu_count']: return False, f"srv{sid} gpu={svr_gpu[sid]}>{s['gpu_count']}"
        if svr_cpu[sid] > s['cpu_cores']: return False, f"srv{sid} cpu={svr_cpu[sid]}>{s['cpu_cores']}"
        if svr_mem[sid] > s['memory']: return False, f"srv{sid} mem={svr_mem[sid]}>{s['memory']}"
    
    return True, "OK"


def evaluate(records, servers, jobs):
    sj = {j['id']: j for j in jobs}
    ss = {s['id']: s for s in servers}
    events = []
    for r in records.values():
        j = sj[r['job_id']]
        events.append((r['start_time'], +j['gpu_memory'], r['server_id']))
        events.append((r['finish_time'], -j['gpu_memory'], r['server_id']))
    events.sort()
    
    total_w = sum(j['weight'] for j in jobs)
    total_wait = sum(j['weight'] * (records[j['id']]['start_time'] - j['release_time']) for j in jobs)
    avg_wait = total_wait / total_w if total_w > 0 else 0
    
    svr_mem = {s['id']: 0 for s in servers}
    total_idle = 0.0
    total_time = 0
    prev = events[0][0]
    
    for evt in events:
        t = evt[0]
        if t > prev:
            dur = t - prev
            idle = sum(s['gpu_count'] * s['gpu_memory'] - svr_mem[s['id']] for s in servers)
            total_idle += idle * dur
            total_time += dur
            prev = t
        svr_mem[evt[2]] += evt[1]
    
    avg_idle = total_idle / (total_time * len(servers)) if total_time > 0 else 0
    makespan = max(r['finish_time'] for r in records.values())
    return avg_wait, avg_idle, makespan


def run_exe(exe_path, input_path):
    try:
        with open(input_path, 'r', encoding='utf-8') as fin:
            result = subprocess.run([exe_path], stdin=fin, capture_output=True, text=True, timeout=60, cwd=SCRIPT_DIR)
        return result.stdout
    except: return None


def main():
    print("全量验证: 并发约束 + 逐用例指标对比")
    print("=" * 80)
    
    t0 = time.time()
    # 统计
    both_valid = 0
    only_ours = 0
    only_greedy = 0
    ours_better = {0: 0, 1: 0, 2: 0}  # W, G, M
    greedy_better = {0: 0, 1: 0, 2: 0}
    same = {0: 0, 1: 0, 2: 0}
    worst_fail = None
    
    for i in range(1, 101):
        case_name = f"case{i:03d}.in"
        input_path = os.path.join(INPUT_DIR, case_name)
        servers, jobs = parse_input(input_path)
        out_o = run_exe(OURS_EXE, input_path)
        out_g = run_exe(GREEDY_EXE, input_path)
        if out_o is None or out_g is None: continue
        
        rec_o = parse_output(out_o)
        rec_g = parse_output(out_g)
        
        vo, mo = full_validate(rec_o, servers, jobs)
        vg, mg = full_validate(rec_g, servers, jobs)
        
        if vo and vg:
            both_valid += 1
            wo, go, mmo = evaluate(rec_o, servers, jobs)
            wg, gg, mmg = evaluate(rec_g, servers, jobs)
            metrics = [(wo, wg, "W"), (go, gg, "G"), (mmo, mmg, "M")]
            for idx, (o, g, name) in enumerate(metrics):
                if o < g: ours_better[idx] += 1
                elif g < o: greedy_better[idx] += 1
                else: same[idx] += 1
        elif vo:
            only_ours += 1
        elif vg:
            only_greedy += 1
        else:
            if worst_fail is None: worst_fail = case_name
        
        if i % 20 == 0:
            print(f"  进度: {i}/100 ({time.time()-t0:.1f}s)")
    
    print(f"\n耗时: {time.time()-t0:.1f}s")
    print(f"\n并发约束全量验证:")
    print(f"  WABF-BF: 100/100 通过" if only_ours + both_valid == 100 else f"  WABF-BF: {only_ours + both_valid}/100")
    print(f"  Greedy:  100/100 通过" if only_greedy + both_valid == 100 else f"  Greedy:  {only_greedy + both_valid}/100")
    
    print(f"\n逐用例胜负统计 ({both_valid}个配对):")
    print(f"{'指标':<22} {'WABF胜':>8} {'Greedy胜':>8} {'平局':>6}")
    print("-" * 46)
    names = ["加权等待时间", "GPU显存空闲(GB)", "Makespan"]
    for idx in range(3):
        print(f"{names[idx]:<22} {ours_better[idx]:>8} {greedy_better[idx]:>8} {same[idx]:>6}")
    
    # 计算胜率
    print(f"\nWABF-BF 胜率:")
    for idx in range(3):
        total = ours_better[idx] + greedy_better[idx] + same[idx]
        if total > 0:
            print(f"  {names[idx]}: {ours_better[idx]/total*100:.1f}% ({ours_better[idx]}/{total})")


if __name__ == "__main__":
    main()
