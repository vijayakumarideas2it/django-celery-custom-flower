"""
Flower configuration, loaded automatically by `celery -A config flower`
when started from the project root.

Every broker below gets its own event listener, task history and worker cache
and is selectable from the "Redis DB" dropdown in the navbar. Set the URLs
through environment variables outside local development, never commit
credentials here.
"""

import os
from dotenv import load_dotenv

load_dotenv()

brokers = {
    # # This project, served by the -A config app so its registered tasks stay usable
    "service1": {
        "label": "Service 1 (DB 0)",
        "broker_url": os.environ.get("CELERY_BROKER_URL_SERVICE_1", "redis://localhost:6379/0"),
        "result_backend": os.environ.get("CELERY_RESULT_BACKEND_SERVICE_1", "redis://localhost:6379/0"),
    },
    "service2": {
        "label": "Service 2 (DB 2)",
        "broker_url": os.environ.get("CELERY_BROKER_URL_SERVICE_2", "redis://localhost:6379/0"),
        "result_backend": os.environ.get("CELERY_RESULT_BACKEND_SERVICE_2", "redis://localhost:6379/0"),
    },
    "service3": {
        "label": "Service 3 (DB 3)",
         "broker_url": os.environ.get("CELERY_BROKER_URL_SERVICE_3", "redis://localhost:6379/0"),
        "result_backend": os.environ.get("CELERY_RESULT_BACKEND_SERVICE_3", "redis://localhost:6379/0"),
    },

    # This project, served by the -A config app so its registered tasks stay usable
    # "service1": {
    #     "label": "Service 1 (DB 0)",
    #     "broker_url": "redis://localhost:6379/0",
    #     "result_backend": "redis://localhost:6379/0",
    # },
    # "service2": {
    #     "label": "Service 2 (DB 2)",
    #     "broker_url": "redis://localhost:6379/2",
    #     "result_backend": "redis://localhost:6379/2",
    # },
    # "service3": {
    #     "label": "Service 3 (DB 3)",
    #     "broker_url": "redis://localhost:6379/3",
    #     "result_backend": "redis://localhost:6379/3",
    # },
}

default_broker = "service1"
