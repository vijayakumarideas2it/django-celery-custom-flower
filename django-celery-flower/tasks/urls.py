from django.urls import path

from .views import StartTaskView, StartCartView, StartShippedView, StartNotificationView


urlpatterns = [
    path(
        "order-task/",
        StartTaskView.as_view(),
        name="order-task",
    ),

    path(
        "cart-task/",
        StartCartView.as_view(),
        name="cart-task",
    ),

    path(
        "shipped-task/",
        StartShippedView.as_view(),
        name="shipped-task",
    ),

    path(
        "notification-task/",
        StartShippedView.as_view(),
        name="notification-task",
    ),
]