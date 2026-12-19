import json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from metrics import Counter, Gauge, Histogram, Registry
from app import handle, structured_log

class TestMetrics(unittest.TestCase):
    def test_counter_inc_and_labels(self):
        c=Counter("hits_total","hits"); c.inc(route="/a"); c.inc(2,route="/a"); c.inc(route="/b")
        self.assertEqual(c.value(route="/a"),3); self.assertEqual(c.value(route="/b"),1)
    def test_counter_rejects_decrease(self):
        with self.assertRaises(ValueError): Counter("x_total","x").inc(-1)
    def test_gauge_set_inc_dec(self):
        g=Gauge("queue_depth","depth"); g.set(5); g.inc(2); g.dec(3); self.assertEqual(g.value(),4)
    def test_histogram_buckets_and_count(self):
        h=Histogram("lat_seconds","lat")
        for v in (0.02,0.2,3.0): h.observe(v,route="/a")
        out="\n".join(h.render())
        self.assertEqual(h.count(route="/a"),3)
        self.assertIn('le="+Inf",route="/a"} 3',out); self.assertIn("lat_seconds_count",out)
    def test_histogram_rejects_negative(self):
        with self.assertRaises(ValueError): Histogram("l","l").observe(-1)
    def test_exposition_format(self):
        r=Registry(); r.requests.inc(route="/health",status="200")
        out=r.render()
        self.assertIn("# HELP http_requests_total",out)
        self.assertIn("# TYPE http_requests_total counter",out)
        self.assertIn('http_requests_total{route="/health",status="200"} 1',out)
        self.assertTrue(out.endswith("\n"))
    def test_label_escaping(self):
        c=Counter("x_total","x"); c.inc(note='a"b')
        self.assertIn('note="a\\"b"', "\n".join(c.render()))
    def test_error_rate_and_alert(self):
        r=Registry()
        for _ in range(3): r.requests.inc(route="/x",status="500")
        for _ in range(2): r.requests.inc(route="/x",status="200")
        self.assertAlmostEqual(r.error_rate(),0.6); self.assertTrue(r.alert_firing())
    def test_alert_needs_min_requests(self):
        r=Registry(); r.requests.inc(route="/x",status="500")
        self.assertFalse(r.alert_firing())
    def test_health_ready_metrics_routes(self):
        r=Registry(); state={"dependency_up":True}
        self.assertEqual(handle("/health",r,state)[0],200)
        self.assertEqual(handle("/ready",r,state)[0],200)
        status,ctype,body=handle("/metrics",r,state)
        self.assertEqual(status,200); self.assertIn("text/plain",ctype); self.assertIn("http_requests_total",body)
    def test_readiness_fails_when_dependency_down(self):
        status,_,body=handle("/ready",Registry(),{"dependency_up":False})
        self.assertEqual(status,503); self.assertEqual(json.loads(body)["status"],"not_ready")
    def test_unknown_route_404_and_demo_error_500(self):
        r=Registry()
        self.assertEqual(handle("/nope",r,{})[0],404)
        self.assertEqual(handle("/demo/error",r,{})[0],500)
    def test_structured_log_is_json(self):
        self.assertEqual(json.loads(structured_log("request",status=200))["status"],200)

if __name__=="__main__": unittest.main()
