from django.urls import path
from . import views

urlpatterns = [
    # Admin dashboard
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),

    # Approve/reject owner
    path('approve/<int:owner_id>/', views.approve_owner, name='approve_owner'),
    path('reject/<int:owner_id>/', views.reject_owner, name='reject_owner'),

    # Users
    path('admin_user/', views.admin_users, name='admin_users'),                 # list all users
    path('view_user/<int:user_id>/', views.admin_users, name='view_user'),       # view single user

    path('users/suspend/<int:user_id>/', views.suspend_user, name='suspend_user'),
    path('users/activate/<int:user_id>/', views.activate_user, name='activate_user'),
    path('users/delete/<int:user_id>/', views.delete_user, name='delete_user'),

    # Restaurants
    path('restaurants/', views.admin_restaurants, name='admin_restaurants'),
    path('restaurants/suspend/<int:res_id>/', views.suspend_restaurant, name='suspend_restaurant'),
    path('restaurants/activate/<int:res_id>/', views.activate_restaurant, name='activate_restaurant'),
    path('restaurants/delete/<int:res_id>/', views.delete_restaurant, name='delete_restaurant'),

    # Reservations
    path('reservations/', views.admin_reservations, name='admin_reservations'),

    # Messages
    path('inbox/', views.admin_inbox, name='admin_inbox'),
    path('chat/<int:owner_id>/', views.admin_chat_history, name='admin_chat_history'),
    path('messages/send/<int:owner_id>/', views.send_message_to_owner, name='send_message_to_owner'),
]
