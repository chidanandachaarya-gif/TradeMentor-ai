from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    # Pages
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('portfolio/', views.portfolio, name='portfolio'),
    path('buy/', views.buy_stocks, name='buy_stocks'),
    path('mentor/', views.ai_mentor, name='ai_mentor'),
    path('screener/', views.screener, name='screener'),
    path('learn/', views.learn, name='learn'),
    path('economy/', views.economy, name='economy'),
    # API
    path('api/stocks/', views.api_stocks, name='api_stocks'),
    path('api/stocks/<str:symbol>/', views.api_stock_detail, name='api_stock_detail'),
    path('api/mentor/', views.api_mentor_chat, name='api_mentor_chat'),
    path('api/buy/', views.api_buy_stock, name='api_buy_stock'),
    path('api/inflation/', views.api_inflation, name='api_inflation'),
]