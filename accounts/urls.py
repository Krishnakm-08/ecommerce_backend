from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register,name='register'),
    path('verify-otp/', views.verify_otp,name='verify_otp'),
    path('resend-otp/', views.resend_otp,name='resend_otp'),
    path('login/', views.login,name='login'),
    path('forgot-password/', views.forgot_password,name='forgot_password'),
    path('reset-password/', views.reset_password,name='reset_password'),
    path('change-password/', views.change_password,name='change_password'),
]
