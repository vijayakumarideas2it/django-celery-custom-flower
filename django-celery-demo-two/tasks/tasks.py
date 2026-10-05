import time

from celery import shared_task

@shared_task(bind=True, queue="demo-two-task")
def process_task(self, should_fail=False):
    self.update_state(
        state="PROGRESS",
        meta={"message": "Task started"},
    )

    time.sleep(10)

    if should_fail:
        raise Exception("Simulated task failure")

    return {
        "message": "Task completed successfully",
        "processed_after": "10 seconds",
    }