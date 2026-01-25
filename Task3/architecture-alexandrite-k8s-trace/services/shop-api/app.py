import os

import httpx
from fastapi import FastAPI
from opentelemetry import trace
from pydantic import BaseModel, Field

from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.exporter.jaeger.thrift import JaegerExporter


def setting_jaeger(fast_api_app: FastAPI):
    tracer = TracerProvider(
       resource=Resource.create({SERVICE_NAME: "shop-api"})
   )
    trace.set_tracer_provider(tracer)
    jaeger_exporter = JaegerExporter(
        agent_host_name="simplest-agent",
        agent_port=6831,
    )
    tracer.add_span_processor(BatchSpanProcessor(jaeger_exporter))

    FastAPIInstrumentor.instrument_app(fast_api_app, tracer_provider=tracer)
    HTTPXClientInstrumentor().instrument()


app = FastAPI()
setting_jaeger(app)

DELIVERY_PRICE = 10_000

MES_API_URL = os.getenv("MES_API_URL", "http://mes-api:8000")


class OrderIn(BaseModel):
    user_id: int
    polygon_number: int = Field(..., gt=0)


class OrderOut(BaseModel):
    price: int
    delivery_price: int


@app.post("/order")
async def make_order(product_in: OrderIn) -> OrderOut:
    tracer = trace.get_tracer(__name__)
    with tracer.start_as_current_span("make_order") as span:
        span.set_attribute("user_id", product_in.user_id)
        span.set_attribute("polygon_number", product_in.polygon_number)
        span.set_attribute("trace_id", span.get_span_context().trace_id)

        timeout = httpx.Timeout(10.0, connect=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                f"{MES_API_URL}/product/price",
                json=product_in.model_dump(mode='json')
            )
            response.raise_for_status()
            product_data = response.json()

        total_price = product_data["price"]
        
        return OrderOut(
            price=total_price,
            delivery_price=DELIVERY_PRICE,
        )


@app.get("/health")
def health_check():
    return {"status": "healthy"}