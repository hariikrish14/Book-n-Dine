# adminpages/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import user_passes_test, login_required
from django.views.decorators.http import require_POST
from django.http import JsonResponse, HttpResponseBadRequest
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Q
from datetime import date

from accounts.models import User
from userpages.models import Booking
from ownerpages.models import Restaurant
from .models import AdminMessage


# ----------------------------
# Helper: Only admins allowed
# ----------------------------
def is_admin(user):
    return getattr(user, "role", None) == "admin" or user.is_superuser


# ----------------------------
# Admin Dashboard
# ----------------------------
@user_passes_test(is_admin, login_url='login')
def admin_dashboard(request):
    total_users = User.objects.filter(role='customer').count()
    total_owners = User.objects.filter(role='restaurant_owner', is_active=True).count()
    pending_owners = User.objects.filter(role='restaurant_owner', is_active=False)

    context = {
        'total_users': total_users,
        'total_owners': total_owners,
        'pending_owners': pending_owners,
    }
    return render(request, 'admin_dashboard.html', context)


# ----------------------------
# Approve / Reject Owners
# ----------------------------
@user_passes_test(is_admin)
def approve_owner(request, owner_id):
    owner = get_object_or_404(User, id=owner_id, role='restaurant_owner')
    owner.is_active = True
    owner.save()
    return redirect('admin_dashboard')


@user_passes_test(is_admin)
def reject_owner(request, owner_id):
    owner = get_object_or_404(User, id=owner_id, role='restaurant_owner')
    owner.delete()
    return redirect('admin_dashboard')


# ----------------------------
# Admin Users Page
# ----------------------------
@user_passes_test(is_admin)
def admin_users(request):
    users = User.objects.all().prefetch_related('restaurants')

    # Search
    query = request.GET.get('q')
    if query:
        users = users.filter(
            Q(username__icontains=query) |
            Q(phone_number__icontains=query) |
            Q(email__icontains=query)
        )

    # Filter by status
    status = request.GET.get('status')
    if status == 'active':
        users = users.filter(is_active=True)
    elif status == 'inactive':
        users = users.filter(is_active=False)

    context = {
        'users': users,
        'query': query or '',
        'status': status or 'all'
    }
    return render(request, 'admin_users.html', context)


@user_passes_test(is_admin)
def suspend_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = False
    user.save()
    return redirect('admin_users')


@user_passes_test(is_admin)
def activate_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = True
    user.save()
    return redirect('admin_users')


@user_passes_test(is_admin)
def delete_user(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.delete()
    return redirect('admin_users')


# ----------------------------
# Restaurants Page
# ----------------------------
@user_passes_test(is_admin)
def admin_restaurants(request):
    restaurants = Restaurant.objects.select_related('owner').all()
    return render(request, 'admin_restaurants.html', {'restaurants': restaurants})


@user_passes_test(is_admin)
def suspend_restaurant(request, res_id):
    r = get_object_or_404(Restaurant, id=res_id)
    if hasattr(r, "is_active"):
        r.is_active = False
        r.save()
    return redirect('admin_restaurants')


@user_passes_test(is_admin)
def activate_restaurant(request, res_id):
    r = get_object_or_404(Restaurant, id=res_id)
    r.is_active = True
    r.save()
    return redirect('admin_restaurants')


@user_passes_test(is_admin)
def delete_restaurant(request, res_id):
    r = get_object_or_404(Restaurant, id=res_id)
    r.delete()
    return redirect('admin_restaurants')


# ----------------------------
# Messaging System (Admin ↔ Owner)
# ----------------------------
@user_passes_test(is_admin)
def admin_inbox(request):
    """
    Shows all messages received by admin.
    """
    messages_inbox = AdminMessage.objects.filter(recipient=request.user).order_by('-created_at')
    owners = User.objects.filter(role='restaurant_owner')
    return render(request, 'admin_message.html', {
        'messages_inbox': messages_inbox,
        'owners': owners
    })


@user_passes_test(is_admin)
@require_POST
def send_message_to_owner(request, owner_id):
    """
    Admin sends a message to a restaurant owner via POST.
    """
    owner = get_object_or_404(User, id=owner_id, role='restaurant_owner')
    text = request.POST.get('text')
    if not text:
        return HttpResponseBadRequest("Message text missing.")

    msg = AdminMessage.objects.create(
        sender=request.user,
        recipient=owner,
        text=text
    )

    # Optional: send email to owner
    if owner.email:
        try:
            send_mail(
                subject="New Message from Admin - Book-n-Dine",
                message=f"You have a new message from admin:\n\n{text}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[owner.email],
                fail_silently=True
            )
            msg.emailed = True
            msg.save()
        except:
            pass

    return JsonResponse({
        "status": True,
        "id": msg.id,
        "text": msg.text,
        "created_at": msg.created_at.isoformat(),
        "sender": request.user.username,
    })


@user_passes_test(is_admin)
def admin_chat_history(request, owner_id):
    """
    Returns all messages between admin and a specific owner in JSON.
    """
    owner = get_object_or_404(User, id=owner_id, role='restaurant_owner')

    msgs = AdminMessage.objects.filter(
        Q(sender=request.user, recipient=owner) |
        Q(sender=owner, recipient=request.user)
    ).order_by("created_at")

    data = [
        {
            "id": m.id,
            "sender": m.sender.username,
            "recipient": m.recipient.username,
            "text": m.text,
            "created_at": m.created_at.isoformat(),
            "seen": m.seen
        }
        for m in msgs
    ]

    return JsonResponse({"messages": data})


# ----------------------------
# Reservations Page
# ----------------------------
@login_required
def admin_reservations(request):
    # Define today first
    today = date.today()

    # Optional: get status filter from query params
    status = request.GET.get('status', 'all')
    query = request.GET.get('q', '')

    # Start with all reservations
    reservations = Booking.objects.all()

    # Filter by search query
    if query:
        reservations = reservations.filter(user__username__icontains=query)

    # Filter by status if not 'all'
    if status != 'all':
        reservations = reservations.filter(status=status)

    # Upcoming reservations
    upcoming_reservations = reservations.filter(date__gte=today).count()

    # Total reservations
    total_reservations = reservations.count()

    # Today's reservations
    total_today = reservations.filter(date=today).count()

    context = {
        'reservations': reservations.order_by('date', 'time'),
        'status': status,
        'query': query,
        'total_reservations': total_reservations,
        'total_today': total_today,
        'upcoming_reservations': upcoming_reservations,
    }
    return render(request, 'admin_reservation.html', context)