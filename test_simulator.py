from simulator import DEFAULT, compare
from math import isclose

rows = compare(DEFAULT)
assert [r['cost'] for r in rows] == [88.8,112.4,118.4]
assert all(r['time']==96 for r in rows)
for gap in (0, 3, 20):
    for hosts in (1, 3, 6):
        for seed in range(10):
            p = dict(DEFAULT, hosts=hosts, interval=gap, seed=seed, vms=60, sites=2)
            results = compare(p)
            assert len({tuple(line[4] for line in r['trace']) for r in results})==1
            for r in results:
                events = {}
                assert 0 < r['util'] <= 100
                for i,d,h,start,duration,end in r['trace']:
                    assert start >= gap*(i-1) and end==start+duration
                    events.setdefault((d,h),[]).extend([(start,1),(end,-1)])
                for timeline in events.values():
                    count = 0
                    for t,change in sorted(timeline):
                        count += change
                        assert 0<=count<=r['capacity']
for r in compare(dict(DEFAULT,vms=1, duration=1)):
    assert isclose(r['energy'],122.5/60000) and r['cost']==0.4
try:
    compare(dict(DEFAULT,cores=9))
except ValueError:
    pass
else:
    raise AssertionError('Impossible VM accepted')
print('All simulator checks passed')
