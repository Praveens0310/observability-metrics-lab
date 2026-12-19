"""HTTP app exposing /health /ready /metrics (stdlib http.server)."""
import json, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from metrics import Registry

REGISTRY=Registry()
STATE={"dependency_up": True}

def structured_log(event,**fields):
    return json.dumps({"event":event,**fields},sort_keys=True)

def handle(path, registry=REGISTRY, state=STATE):
    """Pure routing logic, testable without sockets. Returns (status, content_type, body)."""
    start=time.monotonic()
    if path=="/health":
        status,ctype,body=200,"application/json",json.dumps({"status":"ok"})
    elif path=="/ready":
        if state.get("dependency_up"):
            status,ctype,body=200,"application/json",json.dumps({"status":"ready"})
        else:
            status,ctype,body=503,"application/json",json.dumps({"status":"not_ready","dependency":"synthetic_db"})
    elif path=="/metrics":
        status,ctype,body=200,"text/plain; version=0.0.4",registry.render()
    elif path=="/demo/error":
        status,ctype,body=500,"application/json",json.dumps({"error":"synthetic failure"})
    else:
        status,ctype,body=404,"application/json",json.dumps({"error":"not found"})
    registry.requests.inc(route=path,status=str(status))
    registry.latency.observe(max(time.monotonic()-start,0.0001),route=path)
    return status,ctype,body

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        REGISTRY.inflight.inc()
        try:
            status,ctype,body=handle(self.path)
            print(structured_log("request",path=self.path,status=status))
            data=body.encode()
            self.send_response(status); self.send_header("Content-Type",ctype)
            self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
        finally:
            REGISTRY.inflight.dec()
    def log_message(self,*args): pass

if __name__=="__main__":
    print("serving on http://127.0.0.1:8765 (synthetic local lab)")
    HTTPServer(("127.0.0.1",8765),Handler).serve_forever()
