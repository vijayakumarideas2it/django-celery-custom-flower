# django-celery-custom-flower
Demo Django project with Celery and Custom Flower dashboard

# Django + Celery + Redis + Flower — Command Reference

## 1. Activate Virtual Environment

From the project root:

```bash
source .venv/bin/activate
```

Verify Python:

```bash
python --version
```

---

# 2. Install Project and Flower Dependencies

## 2.1 Install Django Project Dependencies

From the **project root**:

```bash
pip install -r requirements.txt
```

This installs the dependencies defined by the Django project.

---

## 2.2 Install Flower from Local Source

If Flower source code is available inside the project:

```text
project-root/
│
├── flower/
│   ├── flower/
│   ├── requirements/
│   ├── pyproject.toml
│   └── ...
│
├── config/
├── manage.py
├── requirements.txt
└── ...
```

From the **project root**, install Flower in editable mode:

```bash
pip install -e ./flower
```

### What does `-e` mean?

The `-e` option means **editable installation**.

```bash
pip install -e ./flower
```

Python installs Flower as an editable package, so the installed package points to your local Flower source code.

This allows you to modify Flower source files directly and immediately test the changes without reinstalling Flower after every source-code change.

For your customization work, this is useful because you are modifying files such as:

```text
flower/
├── flower/
│   ├── views/
│   ├── events.py
│   ├── tasks.py
│   └── templates/
│       └── tasks.html
```

You can modify the source and restart Flower to test the changes.

### Verify Flower installation

```bash
pip show flower
```

You can also check the editable project location:

```bash
pip show flower
```

Look for:

```text
Editable project location: /path/to/project/flower
```

---

# 3. Start Redis

If Redis is installed through Homebrew:

```bash
brew services start redis
```

Check Redis:

```bash
redis-cli ping
```

Expected:

```text
PONG
```

To stop Redis:

```bash
brew services stop redis
```

---

# 4. Run Django Application

From the Django project root:

```bash
python manage.py runserver
```

Default URL:

```text
http://127.0.0.1:8000/
```

If you want a specific port:

```bash
python manage.py runserver 8000
```

---

# 5. Start Celery Worker

Your application has three queues:

```text
order-celery-queue
payment-celery-queue
notification-celery-queue
```

## Option A — One Worker Listening to All Queues

```bash
celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q order-celery-queue,cart-celery-queue,shipped-celery-queue,notification-celery-queue
```

This single worker consumes tasks from all three queues.

---

# 6. Start Separate Workers for Each Queue

This is useful when testing queue behavior in Flower.

## Order Worker

```bash
celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q order-celery-queue
```

## Payment Worker

```bash
celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q payment-celery-queue
```

## Notification Worker

```bash
celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q notification-celery-queue
```

### Important

Run each worker in a **separate terminal**.

Example:

```text
Terminal 1 → Redis
Terminal 2 → Django
Terminal 3 → Order Worker
Terminal 4 → Payment Worker
Terminal 5 → Notification Worker
Terminal 6 → Flower
```

---

# 7. Why `-E` Is Used

The `-E` option enables Celery events:

```bash
-E
```

Flower uses Celery events to monitor:

* Workers
* Tasks
* Task state
* Task started
* Task succeeded
* Task failed
* Task runtime
* Task events

Without events, Flower may not receive all the information required for monitoring.

---

# 8. Start Flower

Because Flower is installed from your local source code, start it from the project environment:

```bash
celery -A config flower --port=5555
```

Default Flower URL:

```text
http://127.0.0.1:5555
```

Open the URL in your browser.

## Monitoring several Redis databases

Start Flower from the project root so it loads [flowerconfig.py](flowerconfig.py). It lists one broker per service:

```text
service1 → redis://localhost:6379/0   (this project, the -A config app)
service2 → redis://localhost:6379/2
service3 → redis://localhost:6379/3
```

Pick the database from the **Redis DB** dropdown in the navbar. Flower listens to all databases at the same time, so each database keeps its own task history, and switching is instant. The selection is stored in the `flower_broker` cookie.

Override URLs with `SERVICE<N>_BROKER_URL` / `SERVICE<N>_RESULT_BACKEND` environment variables.

API clients select a database with `?broker=service2` or the `X-Flower-Broker: service2` header. `GET /api/brokers` lists the configured keys. Prometheus metrics of another database are served at `/metrics?broker=service2`, and plain `/metrics` is unchanged.

Workers of the other services must run with events enabled (`-E`). Flower also enables them periodically. Tasks of the other services cannot be started with `/api/task/apply`, because their code is not importable here. Use `/api/task/send-task/<name>?broker=service2` instead.

---

# 9. Recommended Startup Order

Start the components in this order:

```text
1. Activate virtual environment
2. Install project + Flower dependencies
3. Redis
4. Django
5. Celery Worker(s)
6. Flower
```

### Terminal 1 — Redis

```bash
brew services start redis
```

Verify:

```bash
redis-cli ping
```

Expected:

```text
PONG
```

### Terminal 2 — Django

```bash
source .venv/bin/activate

python manage.py runserver
```

### Terminal 3 — Order Worker

```bash
source .venv/bin/activate

celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q order-celery-queue
```

### Terminal 4 — Payment Worker

```bash
source .venv/bin/activate

celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q payment-celery-queue
```

### Terminal 5 — Notification Worker

```bash
source .venv/bin/activate

celery -A config worker \
    --loglevel=info \
    --pool=solo \
    -E \
    -Q notification-celery-queue
```

### Terminal 6 — Flower

```bash
source .venv/bin/activate

celery -A config flower --port=5555
```

Open:

```text
http://127.0.0.1:5555
```

---

# 10. Test the Different Tasks

Assuming your tasks are:

```python
@shared_task(bind=True, queue="order-celery-queue")
def long_running_task(self, should_fail=False):
    ...
```

```python
@shared_task(bind=True, queue="payment-celery-queue")
def payment_task(self, should_fail=False):
    ...
```

```python
@shared_task(bind=True, queue="notification-celery-queue")
def notification_task(self, should_fail=False):
    ...
```

Calling:

```python
long_running_task.delay()
```

sends the task to:

```text
order-celery-queue
```

Calling:

```python
payment_task.delay()
```

sends the task to:

```text
payment-celery-queue
```

Calling:

```python
notification_task.delay()
```

sends the task to:

```text
notification-celery-queue
```

---

# 11. Verify Workers

Check active tasks:

```bash
celery -A config inspect active
```

Check registered tasks:

```bash
celery -A config inspect registered
```

Check worker statistics:

```bash
celery -A config inspect stats
```

Check worker connectivity:

```bash
celery -A config inspect ping
```

Expected:

```text
-> worker@hostname: OK
        pong
```

---

# 12. Check Redis

Connect to Redis:

```bash
redis-cli
```

Check Redis information:

```redis
INFO
```

List keys:

```redis
KEYS *
```

Check Celery-related keys:

```redis
KEYS *celery*
```

Exit Redis CLI:

```redis
exit
```

> **Note:** `KEYS *` is suitable for local development/testing, but avoid it on a large production Redis instance because it can block Redis while scanning many keys.

---

# 13. Stop Components

## Stop Django

Press:

```text
CTRL + C
```

## Stop Celery Worker

Press:

```text
CTRL + C
```

## Stop Flower

Press:

```text
CTRL + C
```

## Stop Redis

```bash
brew services stop redis
```

---

# 14. Quick Command Cheat Sheet

| Component                    | Command                                                                                                                       |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| Activate venv                | `source .venv/bin/activate`                                                                                                   |
| Install project dependencies | `pip install -r requirements.txt`                                                                                             |
| Install local Flower         | `pip install -e ./flower`                                                                                                     |
| Start Redis                  | `brew services start redis`                                                                                                   |
| Check Redis                  | `redis-cli ping`                                                                                                              |
| Start Django                 | `python manage.py runserver`                                                                                                  |
| Order worker                 | `celery -A config worker --loglevel=info --pool=solo -E -Q order-celery-queue`                                                |
| Payment worker               | `celery -A config worker --loglevel=info --pool=solo -E -Q payment-celery-queue`                                              |
| Notification worker          | `celery -A config worker --loglevel=info --pool=solo -E -Q notification-celery-queue`                                         |
| All queues worker            | `celery -A config worker --loglevel=info --pool=solo -E -Q order-celery-queue,payment-celery-queue,notification-celery-queue` |
| Start Flower                 | `celery -A config flower --port=5555`                                                                                         |
| Worker ping                  | `celery -A config inspect ping`                                                                                               |
| Active tasks                 | `celery -A config inspect active`                                                                                             |
| Registered tasks             | `celery -A config inspect registered`                                                                                         |
| Worker stats                 | `celery -A config inspect stats`                                                                                              |

---

# 15. Overall Architecture

```text
                       Django
                         |
                         | .delay()
                         v
                    +----------+
                    |  Redis   |
                    |  Broker  |
                    +----+-----+
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
     Order Queue    Payment Queue   Notification Queue
          |              |              |
          v              v              v
     Order Worker   Payment Worker  Notification Worker
          |              |              |
          +--------------+--------------+
                         |
                         v
                    Celery Tasks


                    +---------+
                    | Flower  |
                    | Monitor |
                    +----+----+
                         |
                         v
                Celery Workers/Events
```

## Key Concept

```text
Django
  ↓
Creates task
  ↓
Redis Broker
  ↓
Queue
  ↓
Celery Worker
  ↓
Executes Python task
  ↓
Task Result

Flower
  ↓
Monitors Celery
```

