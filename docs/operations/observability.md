# Observability

The application is instrumented with **OpenTelemetry** for traces, metrics and logs, exported
through an OTel Collector to a **Grafana / Tempo / Loki / Prometheus** stack. It is off unless
`OBSERVABILITY_ENABLE=true`.

## Instrumentation

`core/telemetry.py` installs the providers and instruments the clients; FastAPI traces and measures
its own requests once they are installed:

- **FastAPI** — inbound HTTP requests (the trace root).
- **SQLAlchemy** — database queries, so a slow query shows up inside the request trace.
- **Redis** — cache operations.
- **AWS** — Bedrock invocations from the `ai` context.
- **Logs** — every record at INFO and above, tagged with its trace id.

A request is traceable end-to-end as a single trace:

```mermaid
flowchart LR
    REQ["FastAPI request"] --> UC["application use case"] --> REPO["repository"] --> DB[("PostgreSQL")]
    UC -. ai path .-> BR["Bedrock"]
    REPO -. cache .-> REDIS[("Redis")]
    REQ -. span .-> OTEL["OTel Collector"]
    UC -. span .-> OTEL
    REPO -. span .-> OTEL
    OTEL --> TEMPO["Tempo (traces)"]
    OTEL --> PROM["Prometheus (metrics)"]
    TEMPO --> GRAF["Grafana"]
    PROM --> GRAF
```

## Collector

The OTel Collector configuration lives at `observability/otel-collector.yaml`. It receives
telemetry from the application and exports it to the backends — **Tempo** for traces, **Prometheus**
for metrics and **Loki** for logs.

For local-only work `task observability:up` (`observability/compose.yml`) runs the whole stack;
`task docker:up` must have run first, since they share a network. Prometheus also scrapes the API's
own `/metrics`, which does not depend on `OBSERVABILITY_ENABLE`. In the GitOps lab the backends are **owned by the platform** —
`local-gitops`' `task install` brings up **Grafana** (alongside Argo CD) on each floci-EKS cluster
**before** this app deploys; the app only emits telemetry to them. Grafana is reached over **HTTP**
(`http://`), not HTTPS.

## Dashboards

Grafana dashboards under `observability/grafana/dashboards/` visualize the golden signals:

- **Request latency** (per endpoint).
- **Error rate**.
- **DB connection pool saturation**.
- **Cache hit rate**.

## What "good" looks like

A single request — API → application use case → repository → DB — appears as **one trace** in
Grafana/Tempo, with spans for the HTTP handler, the use case, the SQLAlchemy query, and any Redis or
Bedrock calls along the way. This is the acceptance bar for the observability layer: any request can
be followed across every layer it touches without correlation guesswork.
