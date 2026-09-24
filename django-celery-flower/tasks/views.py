from rest_framework.response import Response
from rest_framework.views import APIView

from .celery_tasks import order_task, cart_task, shipped_task, notification_task


class StartTaskView(APIView):

    def post(self, request):
        should_fail = request.data.get("should_fail", False)

        task = order_task.delay(should_fail)

        return Response({
            "message": "Task started",
            "task_id": task.id,
            "status": "PENDING",
            "should_fail": should_fail,
        })

class StartCartView(APIView):

    def post(self, request):
        should_fail = request.data.get("should_fail", False)

        task = cart_task.delay(should_fail)

        return Response({
            "message": "Task started",
            "task_id": task.id,
            "status": "PENDING",
            "should_fail": should_fail,
        })

class StartShippedView(APIView):

    def post(self, request):
        should_fail = request.data.get("should_fail", False)

        task = shipped_task.delay(should_fail)

        return Response({
            "message": "Task started",
            "task_id": task.id,
            "status": "PENDING",
            "should_fail": should_fail,
        })

class StartNotificationView(APIView):

    def post(self, request):
        should_fail = request.data.get("should_fail", False)

        task = notification_task.delay(should_fail)

        return Response({
            "message": "Task started",
            "task_id": task.id,
            "status": "PENDING",
            "should_fail": should_fail,
        })
