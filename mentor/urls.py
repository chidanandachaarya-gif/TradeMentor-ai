from django.urls import path
from .views import ai_mentor

urlpatterns = [
    path('', ai_mentor, name='mentor'),
]