from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import *
from django.views.decorators.csrf import csrf_exempt
from adminpages .models import *
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest
from django.core.mail import send_mail
from userpages.models import Booking,Review
from datetime import date
from django.db.models import Sum, Count, Q

@login_required(login_url='login')
@login_required
def owner_dashboard(request):
    user = request.user

    # All restaurants for this owner
    restaurants = Restaurant.objects.filter(owner=user)

    # Total restaurants
    total_restaurants = restaurants.count()

    # Total seats across restaurants
    total_seats = restaurants.aggregate(total=Sum('total_seats'))['total'] or 0

    # All bookings for these restaurants
    bookings = Booking.objects.filter(restaurant__in=restaurants)

    # Total bookings
    total_bookings = bookings.count()

    # Today's bookings
    today = timezone.now().date()
    todays_bookings = bookings.filter(date=today).count()  # use 'date' field

    # Monthly earnings (confirmed bookings only)
    start_of_month = today.replace(day=1)
    monthly_earnings = bookings.filter(
        date__gte=start_of_month,
        date__lte=today,
        status='confirmed'
    ).aggregate(total=Sum('price'))['total'] or 0  # use 'price' field

    context = {
        'restaurants': restaurants,
        'total_restaurants': total_restaurants,
        'total_seats': total_seats,
        'total_reservations': total_bookings,
        'todays_reservations': todays_bookings,
        'monthly_earnings': monthly_earnings,
    }

    return render(request, 'owner_dashboard.html', context)

@login_required
def owner_profile(request):
    owner = request.user
    restaurants = Restaurant.objects.filter(owner=owner)  # all restaurants of owner

    if request.method == 'POST':
        restaurant_id = request.POST.get('restaurant_id')
        restaurant = get_object_or_404(Restaurant, id=restaurant_id, owner=owner)

        # Update restaurant details
        restaurant.name = request.POST.get('name')
        restaurant.address = request.POST.get('address')
        restaurant.phone_number = request.POST.get('phone_number')
        restaurant.cuisine_type = request.POST.get('cuisine_type')
        restaurant.opening_hours = request.POST.get('opening_hours')
        restaurant.closing_hours = request.POST.get('closing_hours')
        restaurant.description = request.POST.get('description')
        restaurant.total_seats = request.POST.get('total_seats') or 0
        restaurant.price = request.POST.get('price') or 0.0

        # Update main images if uploaded
        for field in ['cover_image', 'restaurant_image', 'menu_image', 'floor_plan']:
            if field in request.FILES:
                if getattr(restaurant, field):
                    getattr(restaurant, field).delete(save=False)
                setattr(restaurant, field, request.FILES[field])

        restaurant.save()

        # Upload new gallery images
        gallery_files = request.FILES.getlist('gallery_images')
        for file in gallery_files:
            RestaurantImage.objects.create(restaurant=restaurant, image=file)

        messages.success(request, f"{restaurant.name} updated successfully!")
        return redirect('profile')

    context = {
        'restaurants': restaurants,
    }
    return render(request, 'owner_profile.html', context)



@login_required
def edit_owner(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.phone_number = request.POST.get('phone_number')
        user.save()
        messages.success(request, 'Owner details updated successfully!')
    return redirect('profile')


@login_required
def edit_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id, owner=request.user)

    if request.method == 'POST':
        restaurant.name = request.POST.get('name')
        restaurant.address = request.POST.get('address')
        restaurant.phone_number = request.POST.get('phone_number')
        restaurant.total_seats = request.POST.get('total_seats') or 0
        restaurant.price = request.POST.get('price') or 0.0

        # Handle images
        for field in ['cover_image', 'restaurant_image', 'menu_image', 'floor_plan']:
            if field in request.FILES:
                setattr(restaurant, field, request.FILES[field])

        restaurant.save()
        messages.success(request, "Restaurant updated successfully!")
        return redirect('owner_profile')

    return render(request, 'edit_restaurant.html', {'restaurant': restaurant})


@login_required
def add_restaurant(request):
    if request.method == 'POST':
        restaurant = Restaurant.objects.create(
            owner=request.user,
            name=request.POST.get('name'),
            address=request.POST.get('address'),
            phone_number=request.POST.get('phone_number'),
            map_location_link=request.POST.get('map_location_link'),
            cuisine_type=request.POST.get('cuisine_type'),
            opening_hours=request.POST.get('opening_hours'),
            closing_hours=request.POST.get('closing_hours'),
            description=request.POST.get('description'),
            total_seats=request.POST.get('total_seats') or 0
        )
        for field in ['cover_image', 'restaurant_image', 'menu_image', 'floor_plan']:
            if field in request.FILES:
                setattr(restaurant, field, request.FILES[field])

        # Gallery images
        gallery_images = request.FILES.getlist("gallery_images")
        for img in gallery_images:
            RestaurantImage.objects.create(restaurant=restaurant, image=img)

        restaurant.save()
        messages.success(request, 'Restaurant added successfully!')
        return redirect('profile')
    return render(request, 'add_restaurant.html')


@login_required
def delete_restaurant(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id, owner=request.user)
    restaurant.delete()
    messages.success(request, "Restaurant deleted successfully!")
    return redirect('owner_dashboard')

@login_required
def delete_main_image(request, restaurant_id, image_type):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id, owner=request.user)
    
    if image_type == 'cover' and restaurant.cover_image:
        restaurant.cover_image.delete(save=False)
        restaurant.cover_image = None
    elif image_type == 'restaurant_image' and restaurant.restaurant_image:
        restaurant.restaurant_image.delete(save=False)
        restaurant.restaurant_image = None
    elif image_type == 'menu_image' and restaurant.menu_image:
        restaurant.menu_image.delete(save=False)
        restaurant.menu_image = None
    elif image_type == 'floor_plan' and restaurant.floor_plan:
        restaurant.floor_plan.delete(save=False)
        restaurant.floor_plan = None

    restaurant.save()
    return redirect('profile')


@login_required
def delete_restaurant_image(request, image_id):
    image = get_object_or_404(RestaurantImage, id=image_id, restaurant__owner=request.user)
    image.image.delete(save=False)
    image.delete()
    return redirect('profile')


def manage_tables(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id)
    tables = restaurant.tables.all()
    return render(request, 'manage_tables.html', {'restaurant': restaurant, 'tables': tables})

@csrf_exempt
def edit_table(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    if request.method == 'POST':
        table.name = request.POST.get('name')
        table.seats = request.POST.get('seats')
        table.status = request.POST.get('status')
        table.save()
    return redirect('manage_tables', restaurant_id=table.restaurant.id)

@csrf_exempt
def add_table(request, restaurant_id):
    if request.method == 'POST':
        restaurant = get_object_or_404(Restaurant, id=restaurant_id)
        Table.objects.create(
            restaurant=restaurant,
            name=request.POST.get('name'),
            number=request.POST.get('number'),
            seats=request.POST.get('seats')
        )
    return redirect('manage_tables', restaurant_id=restaurant_id)

def delete_table(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    restaurant_id = table.restaurant.id
    table.delete()
    return redirect('manage_tables', restaurant_id=restaurant_id)


def toggle_table_status(request, table_id):
    table = get_object_or_404(Table, id=table_id)
    if table.status == 'available':
        table.status = 'reserved'
    else:
        table.status = 'available'
    table.save()
    return redirect('manage_tables', restaurant_id=table.restaurant.id)



@login_required
def owner_inbox(request):
    if request.user.role != 'restaurant_owner':
        return redirect('login')
    # show all messages where recipient is this owner or sent by this owner (chat)
    messages = AdminMessage.objects.filter(Q(recipient=request.user) | Q(sender=request.user)).order_by('-created_at')[:200]
    # count unread
    unread = AdminMessage.objects.filter(recipient=request.user, seen=False).count()
    return render(request, 'owner_inbox_full.html', {'messages': messages, 'unread_count': unread})

@login_required
@require_POST
def owner_send_reply(request):
    """
    Owner replies to admin. Expects POST: recipient_id, text
    """
    if request.user.role != 'restaurant_owner':
        return HttpResponseBadRequest("Not allowed.")
    text = request.POST.get('text')
    recipient_id = request.POST.get('recipient_id')  # admin id
    if not text or not recipient_id:
        return HttpResponseBadRequest("Missing data.")
    recipient = get_object_or_404(User, id=recipient_id)
    msg = AdminMessage.objects.create(sender=request.user, recipient=recipient, text=text)
    # optional: send email to admin (if admin.email)
    try:
        if recipient.email:
            subject = f"New message from owner — Book-n-Dine"
            body = f"Owner {request.user.get_full_name() or request.user.username} sent:\n\n{text}"
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [recipient.email], fail_silently=True)
            msg.emailed = True
            msg.save()
    except Exception:
        pass
    return JsonResponse({'ok': True, 'id': msg.id, 'created_at': msg.created_at.isoformat()})


@login_required
def mark_messages_seen(request):
    """
    Mark all messages to request.user as seen (owner view).
    """
    AdminMessage.objects.filter(recipient=request.user, seen=False).update(seen=True)
    return JsonResponse({'ok': True})


@login_required
def unread_count_api(request):
    """
    Return unread count for logged in user.
    """
    count = AdminMessage.objects.filter(recipient=request.user, seen=False).count()
    return JsonResponse({'unread': count})

# ------------------------------
# Reservations Page
# ------------------------------
@login_required
def owner_reservations(request):
    bookings = Booking.objects.filter(restaurant__owner=request.user).order_by('-date', '-time')
    restaurants = Restaurant.objects.filter(owner=request.user)

    # Filtering by status/date if GET params exist
    status = request.GET.get('status')
    filter_date = request.GET.get('date')

    if status:
        bookings = bookings.filter(status=status)
    if filter_date:
        bookings = bookings.filter(date=filter_date)

    today_alerts = bookings.filter(date=date.today(), status='confirmed')

    context = {
        'bookings': bookings,
        'today_alerts': today_alerts,
        'filter_status': status or '',
        'filter_date': filter_date or '',
        'restaurants': restaurants,
    }
    return render(request, 'owner_reservation.html', context)


# ------------------------------
# Earnings / Revenue Page
# ------------------------------
@login_required
def owner_earnings(request):
    bookings = Booking.objects.filter(restaurant__owner=request.user, payment_status='paid')
    restaurants = Restaurant.objects.filter(owner=request.user)

    # Overall & monthly earnings
    total_earnings = bookings.aggregate(total=Sum('price'))['total'] or 0
    monthly_earnings = bookings.filter(date__year=date.today().year, date__month=date.today().month).aggregate(total=Sum('price'))['total'] or 0

    # Earnings per restaurant
    earnings_per_restaurant = bookings.values('restaurant__name').annotate(
        total=Sum('price'),
        count=Count('id')
    )

    context = {
        'bookings': bookings,
        'total_earnings': total_earnings,
        'monthly_earnings': monthly_earnings,
        'earnings_per_restaurant': earnings_per_restaurant,
        'restaurants': restaurants,
    }
    return render(request, 'owner_earnings.html', context)


# ------------------------------
# Reviews Page
# ------------------------------
@login_required
def owner_reviews(request):
    reviews = Review.objects.filter(restaurant__owner=request.user).order_by('-created_at')
    restaurants = Restaurant.objects.filter(owner=request.user)
    context = {
        'reviews': reviews,
        'restaurants': restaurants,
    }
    return render(request, 'owner_reviews.html', context)


# ------------------------------
# Help & Support Page
# ------------------------------
@login_required
def owner_help_support(request):
    admin_user = User.objects.filter(role='admin').first()
    messages_inbox = Message.objects.filter(recipient=request.user).order_by('-created_at')

    context = {
        'messages_inbox': messages_inbox,
        'website_info': {
            'name': 'Book-n-Dine',
            'version': '1.0',
            'description': 'Restaurant booking and management system.',
            'admin_email': admin_user.email if admin_user else ''
        }
    }
    return render(request, 'owner_help_support.html', context)


@require_POST
@login_required
def send_message_to_admin(request):
    if request.method == "POST":
        text = request.POST.get("text")
        if text:
            # Assuming there is only one superuser admin
            admin_user = User.objects.filter(role='admin').first()
            if admin_user:
                AdminMessage.objects.create(sender=request.user, recipient=admin_user, text=text)
                messages.success(request, "Message sent successfully!")
            else:
                messages.error(request, "No admin found to send the message.")
        else:
            messages.error(request, "Message cannot be empty.")
    return redirect("owner_help_support")

# ------------------------------
# AJAX Notifications / Alerts
# ------------------------------
@login_required
def owner_today_reservations(request):
    today_bookings = Booking.objects.filter(restaurant__owner=request.user, date=date.today(), status='confirmed')
    return JsonResponse({'count': today_bookings.count()})


@login_required
def owner_unread_count(request):
    count = AdminMessage.objects.filter(recipient=request.user, seen=False).count()
    return JsonResponse({'unread': count})


@login_required
def delete_booking(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, restaurant__owner=request.user)
    if request.method == "POST":
        booking.delete()
        messages.success(request, "Booking deleted successfully.")
    return redirect('owner_reservations')

@login_required
@require_POST
def delete_booking_owner(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, restaurant__owner=request.user)

    if booking.status != "cancelled":
        messages.error(request, "You can only delete cancelled bookings.")
        return redirect("owner_reservations")

    # Delete associated payment if exists
    if hasattr(booking, 'payment') and booking.payment:
        booking.payment.delete()

    booking.delete()
    messages.success(request, "Booking deleted permanently.")
    return redirect("owner_reservations")

