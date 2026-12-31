from django.urls import path
from . import views

urlpatterns = [
    path('portfolio/', views.portfolio, name='portfolio'),
    path('buy/', views.buy_stock, name='buy_stock'),
    
]