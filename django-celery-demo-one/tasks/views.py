from rest_framework.response import Response
from rest_framework.views import APIView

from .tasks import process_task


class CreateTaskView(APIView):

    def post(self, request):
        name = request.data.get("name", "Vijay")

        task = process_task.delay()

        return Response({
            "message": "Task submitted successfully",
            "task_id": task.id,
            "status": "PENDING",
        })
