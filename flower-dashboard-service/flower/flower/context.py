import logging
from functools import cached_property

import celery
from prometheus_client import REGISTRY, CollectorRegistry

from .events import Events, PrometheusMetrics, get_prometheus_metrics
from .inspector import Inspector

logger = logging.getLogger(__name__)


def build_celery_app(key, conf, base_app):
    "Celery app used only to monitor another service's broker"
    # set_as_current=False keeps the project's app as celery.current_app
    capp = celery.Celery(f'flower-{key}', set_as_current=False)
    capp.conf.update(
        broker_url=conf['broker_url'],
        result_backend=conf.get('result_backend'),
        timezone=conf.get('timezone', base_app.conf.timezone),
        accept_content=conf.get('accept_content', base_app.conf.accept_content),
        broker_transport_options=conf.get('broker_transport_options', {}),
    )
    return capp


class BrokerContext:
    "Celery app, event state and inspector of a single broker"

    # pylint: disable=too-many-arguments
    def __init__(self, key, label, capp, options, io_loop, *,
                 is_default=False, events=None):
        self.key = key
        self.label = label
        self.capp = capp
        self.is_default = is_default
        # The default broker keeps the global registry so /metrics and dashboards are unchanged
        if is_default:
            self.registry = REGISTRY
            self.metrics = get_prometheus_metrics()
        else:
            self.registry = CollectorRegistry()
            self.metrics = PrometheusMetrics(registry=self.registry)

        self.inspector = Inspector(io_loop, capp, options.inspect_timeout / 1000.0)
        self.events = events or Events(
            capp,
            io_loop=io_loop,
            # The default broker keeps the existing persistence file
            db=options.db if is_default else f'{options.db}-{key}',
            persistent=options.persistent,
            state_save_interval=options.state_save_interval,
            enable_events=options.enable_events,
            max_workers_in_memory=options.max_workers,
            max_tasks_in_memory=options.max_tasks,
            metrics=self.metrics)

    def __repr__(self):
        return f'<BrokerContext {self.key}>'

    @property
    def workers(self):
        return self.inspector.workers

    def update_workers(self, workername=None):
        return self.inspector.inspect(workername)

    def start(self):
        logger.debug("Starting broker context '%s'...", self.key)
        self.events.start()
        self.update_workers()

    def stop(self):
        self.events.stop()

    @cached_property
    def broker_uri(self):
        with self.capp.connection() as conn:
            return conn.as_uri()

    @cached_property
    def broker_uri_with_password(self):
        with self.capp.connection() as conn:
            return conn.as_uri(include_password=True)

    @cached_property
    def transport(self):
        with self.capp.connection() as conn:
            return getattr(conn.transport, 'driver_type', None)
