import json
import os
import time
from unittest.mock import patch

from celery.events import Event
from prometheus_client import REGISTRY
from tornado.options import options

from tests.unit import AsyncHTTPTestCase
from tests.unit.utils import task_succeeded_events

BROKERS = {
    'service1': {'label': 'Service 1 (DB 0)', 'broker_url': 'redis://localhost:6379/0'},
    'service2': {'label': 'Service 2 (DB 2)', 'broker_url': 'redis://localhost:6379/2',
                 'result_backend': 'redis://localhost:6379/4'},
    'service3': {'label': 'Service 3 (DB 3)', 'broker_url': 'redis://localhost:6379/3'},
}


def feed_task(ctx, task_id, name, worker):
    "Apply a succeeded task's events to the context's state"
    events = [Event('worker-online', hostname=worker)]
    events += task_succeeded_events(worker=worker, name=name, id=task_id)
    for i, event in enumerate(events):
        event['clock'] = i
        event['local_received'] = time.time()
        ctx.events.state.event(event)


class MultiBrokerTestCase(AsyncHTTPTestCase):
    brokers = BROKERS
    default_broker = 'service1'

    def setUp(self):
        for patcher in (
                patch.object(options.mockable(), 'brokers', self.brokers),
                patch.object(options.mockable(), 'default_broker', self.default_broker),
                patch.dict(os.environ, {'FLOWER_UNAUTHENTICATED_API': 'true'})):
            patcher.start()
            self.addCleanup(patcher.stop)
        super().setUp()

    def ctx(self, key):
        return self._app.contexts[key]


class ContextTests(MultiBrokerTestCase):
    def test_one_context_per_broker(self):
        self.assertEqual(['service1', 'service2', 'service3'], list(self._app.contexts))
        self.assertIs(self.ctx('service1'), self._app.default_context)

    def test_default_broker_uses_app(self):
        default = self.ctx('service1')
        self.assertIs(self._app.capp, default.capp)
        self.assertIs(self._app.events, default.events)
        self.assertIs(self._app.inspector, default.inspector)
        self.assertIs(REGISTRY, default.registry)

    def test_other_brokers_are_isolated(self):
        service2, service3 = self.ctx('service2'), self.ctx('service3')
        self.assertIsNot(self._app.capp, service2.capp)
        self.assertEqual('redis://localhost:6379/2', service2.capp.conf.broker_url)
        self.assertEqual('redis://localhost:6379/4', service2.capp.conf.result_backend)
        self.assertEqual('redis://localhost:6379/3', service3.capp.conf.broker_url)
        self.assertIsNot(service2.events.state, service3.events.state)
        self.assertIsNot(service2.inspector.workers, service3.inspector.workers)
        self.assertIsNot(REGISTRY, service2.registry)
        self.assertIsNot(service2.registry, service3.registry)

    def test_persistence_file_per_broker(self):
        # The default broker's Events comes from get_app(), it keeps options.db in production
        self.assertEqual(f'{options.db}-service2', self.ctx('service2').events.db)
        self.assertEqual(f'{options.db}-service3', self.ctx('service3').events.db)

    def test_monitoring_app_does_not_become_current(self):
        import celery
        self.assertIsNot(self.ctx('service2').capp, celery.current_app._get_current_object())


class SelectionTests(MultiBrokerTestCase):
    def setUp(self):
        super().setUp()
        feed_task(self.ctx('service1'), 'task-db0', 'orders.create', 'worker-a')
        feed_task(self.ctx('service2'), 'task-db2', 'billing.charge', 'worker-b')

    def task_ids(self, url, **kwargs):
        r = self.get(url, **kwargs)
        self.assertEqual(200, r.code)
        return list(json.loads(r.body))

    def test_default_broker_without_selection(self):
        self.assertEqual(['task-db0'], self.task_ids('/api/tasks'))

    def test_query_argument(self):
        self.assertEqual(['task-db2'], self.task_ids('/api/tasks?broker=service2'))
        self.assertEqual([], self.task_ids('/api/tasks?broker=service3'))

    def test_header(self):
        self.assertEqual(['task-db2'], self.task_ids(
            '/api/tasks', headers={'X-Flower-Broker': 'service2'}))

    def test_cookie(self):
        self.assertEqual(['task-db2'], self.task_ids(
            '/api/tasks', headers={'Cookie': 'flower_broker=service2'}))

    def test_header_wins_over_cookie(self):
        self.assertEqual(['task-db0'], self.task_ids(
            '/api/tasks', headers={'Cookie': 'flower_broker=service2',
                                   'X-Flower-Broker': 'service1'}))

    def test_unknown_broker_is_rejected(self):
        self.assertEqual(404, self.get('/api/tasks?broker=nope').code)
        self.assertEqual(404, self.get('/api/tasks', headers={'X-Flower-Broker': 'nope'}).code)

    def test_stale_cookie_falls_back_to_default(self):
        self.assertEqual(['task-db0'], self.task_ids(
            '/api/tasks', headers={'Cookie': 'flower_broker=removed'}))

    def test_task_info_is_scoped(self):
        self.assertEqual(200, self.get('/api/task/info/task-db2?broker=service2').code)
        self.assertEqual(404, self.get('/api/task/info/task-db2').code)

    def test_task_page_is_scoped(self):
        self.assertEqual(200, self.get('/task/task-db2?broker=service2').code)
        self.assertEqual(404, self.get('/task/task-db2').code)

    def test_task_types_are_scoped(self):
        r = self.get('/api/task/types?broker=service2')
        self.assertEqual(['billing.charge'], json.loads(r.body)['task-types'])

    def test_workers_are_scoped(self):
        r = self.get('/workers?json=1&broker=service2')
        self.assertEqual(['worker-b'], [w['hostname'] for w in json.loads(r.body)['data']])
        r = self.get('/api/workers?status=1&broker=service2')
        self.assertEqual({'worker-b': True}, json.loads(r.body))

    def test_datatable_is_scoped(self):
        params = ('draw=1&start=0&length=10&search%5Bvalue%5D=&order%5B0%5D%5Bcolumn%5D=0'
                  '&columns%5B0%5D%5Bdata%5D=name&order%5B0%5D%5Bdir%5D=asc')
        r = self.get(f'/tasks/datatable?{params}', headers={'X-Flower-Broker': 'service2'})
        self.assertEqual(['task-db2'], [t['uuid'] for t in json.loads(r.body)['data']])

    def test_inspected_workers_are_scoped(self):
        self.ctx('service2').inspector.workers['worker-b'] = {'registered': ['billing.charge']}
        r = self.get('/api/workers?broker=service2')
        self.assertEqual(['worker-b'], list(json.loads(r.body)))
        self.assertEqual({}, json.loads(self.get('/api/workers').body))

    def test_metrics_are_scoped(self):
        body = self.get('/metrics?broker=service2').body.decode()
        self.assertIn('worker="worker-b"', body)
        self.assertNotIn('worker="worker-a"', body)


class ControlTests(MultiBrokerTestCase):
    def test_rate_limit_accepts_tasks_registered_at_workers(self):
        ctx = self.ctx('service2')
        ctx.inspector.workers['worker-b'] = {'registered': ['billing.charge']}
        with patch.object(ctx.capp.control, 'rate_limit',
                          return_value=[{'worker-b': {'ok': ''}}]) as rate_limit:
            r = self.post('/api/task/rate-limit/billing.charge?broker=service2',
                          body={'workername': 'worker-b', 'ratelimit': '10/m'})
        self.assertEqual(200, r.code)
        rate_limit.assert_called_once()
        self.assertEqual(404, self.post('/api/task/rate-limit/billing.charge',
                                        body={'workername': 'worker-b', 'ratelimit': '10/m'}).code)


class UiTests(MultiBrokerTestCase):
    def test_brokers_api_hides_urls(self):
        r = self.get('/api/brokers?broker=service3')
        self.assertEqual(200, r.code)
        body = json.loads(r.body)
        self.assertEqual('service3', body['current'])
        self.assertEqual('service1', body['default'])
        self.assertEqual([{'key': key, 'label': conf['label']} for key, conf in BROKERS.items()],
                         body['brokers'])
        self.assertNotIn(b'redis://', r.body)

    def test_selector_marks_selected_broker(self):
        page = self.get('/tasks', headers={'Cookie': 'flower_broker=service2'}).body.decode()
        self.assertIn('id="broker-select"', page)
        self.assertIn('id="broker_key"', page)
        self.assertIn('value="service2" id="broker_key"', page)
        selected = page.split('value="service2"', 1)[1].split('>', 1)[0]
        self.assertIn('selected', selected)

    def test_unknown_broker_renders_error_page(self):
        r = self.get('/tasks?broker=nope')
        self.assertEqual(404, r.code)
        self.assertIn("Unknown broker", r.body.decode())


class SingleBrokerTests(AsyncHTTPTestCase):
    def test_no_selector_without_brokers(self):
        self.assertEqual(['default'], list(self._app.contexts))
        page = self.get('/tasks').body.decode()
        self.assertNotIn('id="broker-select"', page)
