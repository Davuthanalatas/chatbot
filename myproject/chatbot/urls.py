from django.urls import path
from backend import views


urlpatterns = [
    path("chat", views.chat_ui, name="chat_ui"),
    path("get_first_message", views.get_first_message, name="get_first_message"),
    path("send_message", views.get_response, name="send_message"),
    path("get_response", views.get_response, name="get_response"),
    path("get_bot_response", views.get_response, name="get_bot_response"),
]
