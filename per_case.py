"""逐用例胜负分析（精简版）"""
import os, subprocess, time

SOL = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\solution"
INPUT_DIR = r"d:\datastruct\算法与设计\Course_design\课程设计相关材料\数据集"
OURS = os.path.join(SOL, "main.exe")
GREEDY = os.path.join(SOL, "greedy_baseline.exe")

def load(f):
    v = list(map(int, open(f).read().split()))
    c = 0; m, n = v[c], v[c+1]; c += 2
    ss = []; [ss.append({'id': i+1, 'gc': v[c], 'gm': v[c+1], 'cc': v[c+2], 'mm': v[c+3]}) or (c := c+4) for i in range(m)]
    jj = []; [jj.append({'id': i+1, 'rt': v[c], 'dr': v[c+1], 'mg': v[c+2], 'gmx': v[c+3], 'cc': v[c+4], 'mm': v[c+5], 'wt': v[c+6]}) or (c := c+7) for i in range(n)]
    return ss, jj

def parse(text):
    rec = {}
    for l in text.strip().split('\n'):
        if not l.strip(): continue
        p = l.split()
        if len(p) != 5: continue
        j, s, st, g, ft = map(int, p)
        rec[j] = {'s': s, 'st': st, 'g': g, 'ft': ft}
    return rec

def ev(rec, ss, jj):
    sj = {j['id']: j for j in jj}
    es = []
    for r in rec.values():
        j = sj[r['s']]
        es.append((r['st'], +j['gmx'], r['s']))
        es.append((r['ft'], -j['gmx'], r['s']))
    es.sort()
    
    # 加权等待
    wid = sum(j['wt'] * (rec[j['id']]['st'] - j['rt']) for j in jj)
    tw = sum(j['wt'] for j in jj)
    w = wid / tw if tw > 0 else 0
    
    # GPU空闲
    sm = {s['id']: 0 for s in ss}
    ti = 0; il = 0.0; pv = es[0][0]
    for e in es:
        if e[0] > pv:
            dr = e[0] - pv
            il += sum(s['gc'] * s['gm'] - sm[s['id']] for s in ss) * dr
            ti += dr
            pv = e[0]
        sm[e[2]] += e[1]
    g = il / (ti * len(ss)) if ti > 0 else 0
    m = max(r['ft'] for r in rec.values())
    return w, g, m

def run(exe, inp):
    try:
        r = subprocess.run([exe], stdin=open(inp, 'r'), capture_output=True, text=True, timeout=60, cwd=SOL)
        return r.stdout
    except:
        return None

ob = [0, 0, 0]   # ours better
gb = [0, 0, 0]   # greedy better
sm = [0, 0, 0]   # same
worst_ours = []   # cases where greedy wins on specific metrics

t0 = time.time()
for i in range(1, 101):
    cn = f"case{i:03d}.in"
    ip = os.path.join(INPUT_DIR, cn)
    ss, jj = load(ip)
    oo = run(OURS, ip); og = run(GREEDY, ip)
    if oo is None or og is None: continue
    ro = parse(oo); rg = parse(og)
    wo, go, mo = ev(ro, ss, jj)
    wg, gg, mg = ev(rg, ss, jj)
    
    for idx, (a, b) in enumerate([(wo, wg), (go, gg), (mo, mg)]):
        if a < b: ob[idx] += 1
        elif b < a: 
            gb[idx] += 1
            if idx == 1: worst_ours.append((cn, go, gg, go-gg))

print(f"耗时: {time.time()-t0:.1f}s\n")
print("逐用例胜负统计 (100个用例):")
labels = ['加权等待时间', 'GPU显存空闲', 'Makespan']
for idx in range(3):
    t = ob[idx] + gb[idx] + sm[idx]
    if t > 0:
        print(f"  {labels[idx]:14s}:  WABF胜 {ob[idx]:>3}   Greedy胜 {gb[idx]:>3}   平 {sm[idx]:>3}   (胜率 {ob[idx]/t*100:.1f}%)")

if worst_ours:
    print(f"\nGPU显存空闲输给Greedy的用例 ({len(worst_ours)}个):")
    for cn, go, gg, diff in worst_ours[:10]:
        print(f"  {cn}: WABF={go:.2f} Greedy={gg:.2f} diff={diff:+.2f}")

# 找出任何指标输给greedy的用例
print("\n任何指标不如Greedy的用例:")
losers = set()
for i in range(100):
    cn = f"case{i+1:03d}.in"
    # recheck
    ip = os.path.join(INPUT_DIR, cn)
    ss, jj = load(ip)
    oo = run(OURS, ip); og = run(GREEDY, ip)
    if oo is None or og is None: continue
    ro = parse(oo); rg = parse(og)
    wo, go, mo = ev(ro, ss, jj)
    wg, gg, mg = ev(rg, ss, jj)
    worse = []
    if wo > wg: worse.append(f"W({wo:.0f}>{wg:.0f})")
    if go > gg: worse.append(f"G({go:.1f}>{gg:.1f})")
    if mo > mg: worse.append(f"M({mo:.0f}>{mg:.0f})")
    if worse: losers.add(f"  {cn}: {', '.join(worse)}")

if losers:
    for l in sorted(losers)[:20]:
        print(l)
else:
    print("  所有100个用例在所有三项指标上均不输于Greedy！")
