from django.urls import path
from . import views

urlpatterns = [
    # --------------------------------------
    # Restaurant exploration / profile
    # --------------------------------------
    path('', views.explore_restaurants, name='explore_restaurants'),
    path('homepage/', views.explore_restaurants, name='user_homepage'),

    # Profile edit (two URLs allowed)
    path("profile/edit/", views.edit_userprofile, name="edit_userprofile"),
    path("edit_userprofile/", views.edit_userprofile), 

    path('change-password/', views.change_password, name='change_password'),

    path('restaurant/<int:id>/', views.restaurant_detail, name='restaurant_detail'),
    path('restaurant/<int:restaurant_id>/book/', views.book_table, name='book_table'),

    # --------------------------------------
    # Wishlist
    # --------------------------------------
    path('wishlist/', views.saved_rest, name='wishlist'),
    path('wishlist/toggle/<int:restaurant_id>/', views.toggle_wishlist, name='toggle_wishlist'),

    # --------------------------------------
    # Booking → Confirmation → Payment
    # --------------------------------------
    path('booking/<int:booking_id>/confirm/', views.booking_confirm, name='booking_confirm'),

    path('booking/<int:booking_id>/confirm-and-pay/', views.booking_confirm_and_pay, name='booking_confirm_and_pay'),

    path('payment/verify/', views.payment_verify, name='payment_verify'),

    path('booking/<int:booking_id>/success/', views.payment_success, name='payment_success'),

    # --------------------------------------
    # My bookings + History
    # --------------------------------------
    path('my-bookings/', views.my_bookings, name='my_bookings'),

    path('booking/history/', views.booking_history, name='booking_history'),
    path("bookings/cancel/<int:booking_id>/", views.cancel_booking, name="cancel_booking"),
    path('bookings/delete/<int:booking_id>/', views.delete_booking_user, name='user_delete_booking'),

    path("reservations/", views.user_reservations, name="user_reservations"),
    path("reservation/<int:booking_id>/cancel/", views.cancel_reservation, name="cancel_reservation"),
    path("reservation/<int:booking_id>/delete/", views.delete_reservation, name="delete_reservation"),
    path('get-available-tables/', views.get_available_tables, name='get_available_tables'),
    path('restaurant/<int:restaurant_id>/review/', views.add_review, name='add_review'),


]
