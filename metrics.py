"""Tiny Prometheus-style metrics registry (stdlib only, synthetic lab)."""
import threading

def _labels(labels):
    if not labels: return ""
    parts=[]
    for k in sorted(labels):
        v=str(labels[k]).replace("\\","\\\\").replace('"','\\"').replace("\n","\\n")
        parts.append(f'{k}="{v}"')
    return "{"+",".join(parts)+"}"

class Counter:
    def __init__(self,name,help_text):
        self.name,self.help=name,help_text; self._v={}; self._lock=threading.Lock()
    def inc(self,amount=1,**labels):
        if amount<0: raise ValueError("counter cannot decrease")
        key=tuple(sorted(labels.items()))
        with self._lock: self._v[key]=self._v.get(key,0)+amount
    def value(self,**labels): return self._v.get(tuple(sorted(labels.items())),0)
    def render(self):
        lines=[f"# HELP {self.name} {self.help}",f"# TYPE {self.name} counter"]
        for key in sorted(self._v): lines.append(f"{self.name}{_labels(dict(key))} {self._v[key]}")
        return lines

class Gauge:
    def __init__(self,name,help_text):
        self.name,self.help=name,help_text; self._v={}
    def set(self,value,**labels): self._v[tuple(sorted(labels.items()))]=value
    def inc(self,amount=1,**labels):
        k=tuple(sorted(labels.items())); self._v[k]=self._v.get(k,0)+amount
    def dec(self,amount=1,**labels): self.inc(-amount,**labels)
    def value(self,**labels): return self._v.get(tuple(sorted(labels.items())),0)
    def render(self):
        lines=[f"# HELP {self.name} {self.help}",f"# TYPE {self.name} gauge"]
        for key in sorted(self._v): lines.append(f"{self.name}{_labels(dict(key))} {self._v[key]}")
        return lines

class Histogram:
    BUCKETS=(0.01,0.05,0.1,0.25,0.5,1.0,2.5,5.0)
    def __init__(self,name,help_text):
        self.name,self.help=name,help_text; self._obs={}
    def observe(self,value,**labels):
        if value<0: raise ValueError("negative observation")
        self._obs.setdefault(tuple(sorted(labels.items())),[]).append(value)
    def count(self,**labels): return len(self._obs.get(tuple(sorted(labels.items())),[]))
    def render(self):
        lines=[f"# HELP {self.name} {self.help}",f"# TYPE {self.name} histogram"]
        for key in sorted(self._obs):
            vals=self._obs[key]; labels=dict(key)
            for b in self.BUCKETS:
                c=sum(1 for v in vals if v<=b)
                lines.append(f"{self.name}_bucket{_labels({**labels,'le':str(b)})} {c}")
            lines.append(f"{self.name}_bucket{_labels({**labels,'le':'+Inf'})} {len(vals)}")
            lines.append(f"{self.name}_sum{_labels(labels)} {sum(vals):.6f}")
            lines.append(f"{self.name}_count{_labels(labels)} {len(vals)}")
        return lines

class Registry:
    def __init__(self):
        self.requests=Counter("http_requests_total","Total HTTP requests by route and status")
        self.inflight=Gauge("http_inflight_requests","Requests currently being handled")
        self.latency=Histogram("http_request_duration_seconds","Request latency in seconds")
        self.dependency_up=Gauge("dependency_up","1 if synthetic dependency is up, else 0")
        self.dependency_up.set(1,dependency="synthetic_db")
    def render(self):
        lines=[]
        for m in (self.requests,self.inflight,self.latency,self.dependency_up):
            lines+=m.render()
        return "\n".join(lines)+"\n"
    def error_rate(self):
        total=sum(self.requests._v.values())
        if not total: return 0.0
        errors=sum(v for k,v in self.requests._v.items() if dict(k).get("status","").startswith("5"))
        return errors/total
    def alert_firing(self,threshold=0.2,min_requests=5):
        total=sum(self.requests._v.values())
        return total>=min_requests and self.error_rate()>threshold
