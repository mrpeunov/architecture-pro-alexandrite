import asyncio
from random import random

from fastapi import FastAPI
from opentelemetry import trace
from pydantic import BaseModel, Field

from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter


def setting_jaeger(fast_api_app: FastAPI):
    tracer = TracerProvider(
       resource=Resource.create({SERVICE_NAME: "mes-api"})
   )
    trace.set_tracer_provider(tracer)
    jaeger_exporter = JaegerExporter(
        agent_host_name="simplest-agent",
        agent_port=6831,
    )
    tracer.add_span_processor(BatchSpanProcessor(jaeger_exporter))

    FastAPIInstrumentor.instrument_app(fast_api_app, tracer_provider=tracer)


app = FastAPI()
setting_jaeger(app)

BASE_PRICE = 10_000
POLYGON_PRICE = 150


class ProductIn(BaseModel):
    user_id: int
    polygon_number: int = Field(..., gt=0)


class ProductOut(BaseModel):
    price: int

@app.post("/product/price")
async def calc_product_price(product_in: ProductIn) -> ProductOut:
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span("calc_product") as span:
        span.set_attribute("user_id", product_in.user_id)
        span.set_attribute("polygon_number", product_in.polygon_number)
        span.set_attribute("trace_id", span.get_span_context().trace_id)
    return ProductOut(price=BASE_PRICE + product_in.polygon_number * POLYGON_PRICE)


@app.get("/health")
def health_check():
    return {"status": "healthy"}