# Observability Metrics Lab (synthetic, local)

Small Python-stdlib lab demonstrating observability basics on synthetic data:
Prometheus-style text exposition, `/health`, `/ready`, and `/metrics` endpoints,
request counters / latency histogram, structured JSON logs, and a simple
error-rate alert rule evaluated in code.

## Honest scope
- Synthetic/local lab only. No Docker, no Prometheus server, no Grafana,
  and no production deployment are claimed or used.
- The metrics format follows the Prometheus text exposition style
  (`# HELP` / `# TYPE`, labelled samples) so a real scraper could parse it,
  but nothing here was scraped by a real Prometheus instance.

## Run
```bash
python3 -m unittest discover -s tests -v
python3 app.py            # serves on http://127.0.0.1:8765
curl localhost:8765/health; curl localhost:8765/metrics
```

## What it shows
- Counter / Gauge / Histogram-lite registry with label handling and escaping
- Health vs readiness (readiness flips when a synthetic dependency is down)
- Per-route/status request counting and latency buckets
- Alert rule: fires when 5xx ratio over recorded requests exceeds a threshold
