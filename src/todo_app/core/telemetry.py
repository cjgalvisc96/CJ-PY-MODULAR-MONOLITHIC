"""OpenTelemetry: traces, metrics and logs over OTLP — on when OBSERVABILITY_ENABLE=true."""

import logging
from typing import TYPE_CHECKING

from opentelemetry import metrics, trace
from opentelemetry.exporter.otlp.proto.grpc.log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.botocore import BotocoreInstrumentor
from opentelemetry.instrumentation.logging.handler import LoggingHandler
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.logs import set_logger_provider
from opentelemetry.metrics import Observation
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncEngine

    from todo_app.core.config import Settings


def configure_telemetry(settings: Settings, engine: AsyncEngine) -> bool:
    """Install the global telemetry providers; return whether telemetry is on."""
    if not settings.observability_enable:
        return False
    endpoint = settings.otel_exporter_otlp_endpoint
    resource = Resource.create(
        {"service.name": settings.app_name, "deployment.environment": settings.owner}
    )

    tracer_provider = TracerProvider(resource=resource)
    tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    trace.set_tracer_provider(tracer_provider)

    reader = PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=endpoint))
    metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[reader]))

    # Logs: what the app logs at INFO and above is also exported, tagged with its trace.
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(
        BatchLogRecordProcessor(OTLPLogExporter(endpoint=endpoint))
    )
    set_logger_provider(logger_provider)
    handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    handler.addFilter(lambda record: not record.name.startswith("opentelemetry"))  # not its own
    logging.getLogger().addHandler(handler)

    # Database: one client span per statement, inside the request's trace.
    SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
    # The instrumentation reports used and idle connections; this adds the pool's limit.
    limit = settings.db_pool_size + settings.db_pool_max_overflow
    metrics.get_meter(__name__).create_observable_gauge(
        "db.client.connections.max", callbacks=[lambda _: [Observation(limit)]]
    )

    # Redis and AWS (Bedrock) calls: client spans inside the request's trace too.
    RedisInstrumentor().instrument()
    BotocoreInstrumentor().instrument()
    return True
