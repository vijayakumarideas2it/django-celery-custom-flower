import prometheus_client

from ..views import BaseHandler


class Metrics(BaseHandler):
    async def get(self):
        # /metrics?broker=<key> serves another broker's metrics, plain /metrics the default one
        self.application.purge_offline_worker_metrics(self.ctx)
        self.write(prometheus_client.generate_latest(self.ctx.registry))
        self.set_header("Content-Type", "text/plain")


class Healthcheck(BaseHandler):
    async def get(self):
        self.write("OK")
