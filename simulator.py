"""A deterministic discrete-event model. Time is measured in minutes."""
import random
import heapq

FIELDS = {
    'sites': ('Datacenters', 1, 1, 4),
    'hosts': ('Hosts per center', 4, 1, 12),
    'cpu': ('Cores / host', 8, 1, 128),
    'ram': ('RAM / host (GB)', 32, 1, 512),
    'disk': ('Disk / host (GB)', 500, 1, 5000),
    'rate': ('₹ / host hour', 24, 1, 5000),
    'vms': ('VM requests', 10, 1, 300),
    'cores': ('vCPU / VM', 2, 1, 128),
    'memory': ('RAM / VM (GB)', 4, 1, 512),
    'size': ('Disk / VM (GB)', 40, 1, 5000),
    'duration': ('Max job (min)', 90, 1, 1440),
    'interval': ('Arrival gap (min)', 3, 0, 60),
    'seed': ('Random seed', 20, 0, 99999)
}
DEFAULT = {k: v[1] for k, v in FIELDS.items()}
POLICIES = ('First Fit', 'Round Robin', 'Least Loaded')
GOALS = {'cost':'Lowest cost', 'energy':'Lowest energy', 'time':'Fastest finish'}

def compare(p):
    if any(type(p.get(k)) is not int or not lo <= p[k] <= hi
           for k, (_, _, lo, hi) in FIELDS.items()):
        raise ValueError('Check the allowed range for each field.')
    capacity = min(p['cpu']//p['cores'], p['ram']//p['memory'], p['disk']//p['size'])
    if not capacity:
        raise ValueError('One VM exceeds host capacity. Check cores, RAM and disk.')
    rng = random.Random(p['seed'])
    jobs = [rng.randint(1, p['duration']) for _ in range(p['vms'])]
    return [simulate(p, jobs, capacity, policy) for policy in POLICIES]

def simulate(p, jobs, capacity, policy):
    n = p['hosts'] * p['sites']
    counts, ends = [0]*n, [0]*n
    events, trace = [], []
    pointer = now = 0
    for i, duration in enumerate(jobs, 1):
        now = max(now, (i-1)*p['interval'])
        while events and events[0][0] <= now:
            _, host = heapq.heappop(events)
            counts[host] -= 1
        if len(events) == capacity*n:
            now = events[0][0]
            while events and events[0][0] == now:
                _, host = heapq.heappop(events)
                counts[host] -= 1
        available = [h for h in range(n) if counts[h] < capacity]
        if policy == 'First Fit':
            h = available[0]
        elif policy == 'Round Robin':
            h = min(available, key=lambda j: (j-pointer) % n)
            pointer = (h+1) % n
        else:
            h = min(available, key=lambda j: counts[j])
        finish = now + duration
        counts[h] += 1
        heapq.heappush(events, (finish, h))
        ends[h] = max(ends[h], finish)
        trace.append([i, h//p['hosts']+1, h%p['hosts']+1, now, duration, finish])
    minutes = sum(ends)
    busy = sum(jobs)*p['cores']/p['cpu']
    return dict(name=policy, time=max(ends), cost=minutes*p['rate']/60,
                energy=(90*minutes+130*busy)/60000, util=100*busy/minutes,
                active=sum(bool(x) for x in ends), capacity=capacity,
                trace=trace, ends=ends)
