import time

from celery import shared_task


@shared_task(bind=True, queue="order-celery-queue")
def order_task(self, should_fail=False):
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

@shared_task(bind=True, queue="cart-celery-queue")
def cart_task(self, should_fail=False):
    self.update_state(
        state="PROGRESS",
        meta={"message": "cart task started"},
    )

    time.sleep(15)

    if should_fail:
        raise Exception("Simulated cart task failure")

    return {
        "message": "Cart task completed successfully",
        "processed_after": "15 seconds",
    }

@shared_task(bind=True, queue="shipped-celery-queue")
def shipped_task(self, should_fail=False):
    self.update_state(
        state="PROGRESS",
        meta={"message": "shipped task started"},
    )

    time.sleep(20)

    if should_fail:
        raise Exception("Simulated shipped task failure")

    return {
        "message": "Shipped task completed successfully",
        "processed_after": "20 seconds",
    }

@shared_task(bind=True, queue="notification-celery-queue")
def notification_task(self, should_fail=False):
    self.update_state(
        state="PROGRESS",
        meta={"message": "notification task started"},
    )

    time.sleep(20)

    if should_fail:
        raise Exception("Simulated notification task failure")

    return {
        "message": "Notification task completed successfully",
        "processed_after": "20 seconds",
    }