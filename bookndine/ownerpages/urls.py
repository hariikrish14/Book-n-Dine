from django.urls import path
from . import views

urlpatterns = [
    path('owner_dashboard/', views.owner_dashboard, name='owner_dashboard'),
    path('profile/', views.owner_profile, name='profile'),
    path('edit_owner/', views.edit_owner, name='edit_owner'),
    path('edit_restaurant/<int:restaurant_id>/', views.edit_restaurant, name='edit_restaurant'),
    path('add_restaurant/', views.add_restaurant, name='add_restaurant'),
    path('delete_restaurant/<int:restaurant_id>/', views.delete_restaurant, name='delete_restaurant'),
    path('restaurant/image/delete/main/<int:restaurant_id>/<str:image_type>/', views.delete_main_image, name='delete_main_image'),
    path('restaurant/image/delete/<int:image_id>/',views.delete_restaurant_image, name='delete_restaurant_image'),
    path('owner/manage-tables/<int:restaurant_id>/', views.manage_tables, name='manage_tables'),
    path('owner/add-table/<int:restaurant_id>/', views.add_table, name='add_table'),
    path('owner/edit-table/<int:table_id>/', views.edit_table, name='edit_table'),
    path('owner/delete-table/<int:table_id>/', views.delete_table, name='delete_table'),
    path('owner/toggle-table-status/<int:table_id>/', views.toggle_table_status, name='toggle_table_status'),

    path('owner/inbox/', views.owner_inbox, name='owner_inbox'),
    path('owner/reply/', views.owner_send_reply, name='owner_send_reply'),
    path('owner/mark_seen/', views.mark_messages_seen, name='mark_messages_seen'),
    path('unread_count/', views.unread_count_api, name='unread_count_api'),

    path('owner/inbox/', views.owner_inbox, name='owner_inbox'),
    path('owner/reply/', views.owner_send_reply, name='owner_send_reply'),
    path('owner/mark_seen/', views.mark_messages_seen, name='mark_messages_seen'),
    path('unread_count/', views.unread_count_api, name='unread_count_api'),

    path('owner/reservations/', views.owner_reservations, name='owner_reservations'),
    path('owner/earnings/', views.owner_earnings, name='owner_earnings'),
    path('owner/reviews/', views.owner_reviews, name='owner_reviews'),
    path('owner/help-support/', views.owner_help_support, name='owner_help_support'),
    path('bookings/delete/<int:booking_id>/', views.delete_booking_owner, name='owner_delete_booking'),
    path('send-message-to-admin/', views.send_message_to_admin, name='owner_send_message'),
]
