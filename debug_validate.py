import subprocess, os, sys

INPUT_DIR = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\数据集"
EXE = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\solution\main.exe"

# 测试所有用例
for i in range(1, 101):
    case = f"case{i:03d}.in"
    input_path = os.path.join(INPUT_DIR, case)

    with open(input_path, 'r') as f:
        vals = list(map(int, f.read().split()))
    cursor = 0
    m, n = vals[cursor], vals[cursor + 1]
    cursor += 2
    servers = []
    for sid in range(1, m + 1):
        gpc, gmem, cc, mem = vals[cursor:cursor + 4];
        cursor += 4
        servers.append({'id': sid, 'gpu_count': gpc, 'gpu_memory': gmem, 'cpu_cores': cc, 'memory': mem})
    jobs = []
    for jid in range(1, n + 1):
        rt, dur, mg, gmem, cc, mem, w = vals[cursor:cursor + 7];
        cursor += 7
        jobs.append({'id': jid, 'release_time': rt, 'duration': dur, 'min_gpu': mg,
                     'gpu_memory': gmem, 'cpu_cores': cc, 'memory': mem, 'weight': w})

    result = subprocess.run([EXE], stdin=open(input_path, 'r'), capture_output=True, text=True, timeout=60)
    lines = result.stdout.strip().split('\n')
    records = {}
    for line in lines:
        if not line.strip(): continue
        parts = line.strip().split()
        if len(parts) != 5:
            print(f"{case}: bad line: |{line.strip()}|")
            continue
        jid, sid, st, gu, ft = map(int, parts)
        records[jid] = {'job_id': jid, 'server_id': sid, 'start_time': st, 'gpu_used': gu, 'finish_time': ft}

    if len(records) != n:
        print(f"{case}: FAIL - records={len(records)}, expected={n}")
        missing = [x for x in range(1, n + 1) if x not in records]
        extra = [x for x in records if x > n]
        print(f"  missing: {missing[:10]}, extra: {extra[:10]}")
        continue

    # 基础校验
    ok = True
    for j in jobs:
        jid = j['id']
        rec = records[jid]
        svr = servers[rec['server_id'] - 1]
        if rec['start_time'] < j['release_time']:
            print(f"{case}: FAIL - job {jid} start_time={rec['start_time']} < release={j['release_time']}")
            ok = False
            break
        if rec['finish_time'] != rec['start_time'] + j['duration']:
            print(f"{case}: FAIL - job {jid} finish_time={rec['finish_time']} != start+{j['duration']}")
            ok = False
            break
        if rec['gpu_used'] < j['min_gpu']:
            print(f"{case}: FAIL - job {jid} gpu_used={rec['gpu_used']} < min_gpu={j['min_gpu']}")
            ok = False
            break
        if rec['gpu_used'] > svr['gpu_count']:
            print(f"{case}: FAIL - job {jid} gpu_used={rec['gpu_used']} > server_gpu={svr['gpu_count']}")
            ok = False
            break
        if rec['gpu_used'] * svr['gpu_memory'] < j['gpu_memory']:
            print(f"{case}: FAIL - job {jid} gpu_mem {rec['gpu_used']}*{svr['gpu_memory']}={rec['gpu_used']*svr['gpu_memory']} < {j['gpu_memory']}")
            ok = False
            break
        if j['cpu_cores'] > svr['cpu_cores']:
            print(f"{case}: FAIL - job {jid} cpu={j['cpu_cores']} > svr_cpu={svr['cpu_cores']}")
            ok = False
            break
        if j['memory'] > svr['memory']:
            print(f"{case}: FAIL - job {jid} mem={j['memory']} > svr_mem={svr['memory']}")
            ok = False
            break

    if not ok:
        continue

    # 并发校验：只检查时间端点（事件点）
    makespan = max(r['finish_time'] for r in records.values())
    event_times = set()
    for r in records.values():
        event_times.add(r['start_time'])
        event_times.add(r['finish_time'])
    event_times = sorted(event_times)

    for svr in servers:
        sid = svr['id']
        srv_recs = [r for r in records.values() if r['server_id'] == sid]
        for t in event_times:
            gpu_used = sum(r['gpu_used'] for r in srv_recs if r['start_time'] <= t < r['finish_time'])
            cpu_used = sum(jobs[r['job_id'] - 1]['cpu_cores'] for r in srv_recs if r['start_time'] <= t < r['finish_time'])
            mem_used = sum(jobs[r['job_id'] - 1]['memory'] for r in srv_recs if r['start_time'] <= t < r['finish_time'])
            if gpu_used > svr['gpu_count']:
                print(f"{case}: FAIL - t={t} srv{sid} gpu={gpu_used}>{svr['gpu_count']}")
                ok = False
                break
            if cpu_used > svr['cpu_cores']:
                print(f"{case}: FAIL - t={t} srv{sid} cpu={cpu_used}>{svr['cpu_cores']}")
                ok = False
                break
            if mem_used > svr['memory']:
                print(f"{case}: FAIL - t={t} srv{sid} mem={mem_used}>{svr['memory']}")
                ok = False
                break
        if not ok:
            break

    if ok:
        print(f"{case}: PASS (servers={m}, jobs={n}, makespan={makespan})")
    else:
        break
