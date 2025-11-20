from django.urls import path
from accounts import views

urlpatterns = [
    path('user_register', views.user_register, name='user_register'),
    path('', views.login_view, name='login'),
    path('user_logout/',views.user_logout,name='user_logout'),
    path('owner_register',views.owner_register,name='owner_register'),
    path('intro/', views.intro, name='intro'),
    path('intro-complete/', views.intro_complete, name='intro_complete'),
    
]