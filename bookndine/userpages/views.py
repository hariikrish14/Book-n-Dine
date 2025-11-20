# userpages/views.py
from decimal import Decimal
from pathlib import Path
import qrcode
import razorpay
from django.contrib.auth import update_session_auth_hash
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponseForbidden, HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.db.models import Q
from datetime import datetime, timedelta
from django.core.serializers.json import DjangoJSONEncoder
import json
from .models import Booking, Wishlist, Payment,Review
from ownerpages.models import Restaurant, Table
from datetime import date

# Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


# -------------------------
# User profile & exploration
# -------------------------
def edit_userprofile(request):
    user = request.user
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        phone_number = request.POST.get("phone_number", "").strip()
        address = request.POST.get("address", "").strip()

        if not username or not email:
            messages.error(request, "Username and email are required.")
            return redirect("edit_userprofile")

        user.username = username
        user.email = email
        if hasattr(user, "phone_number"):
            user.phone_number = phone_number
        if hasattr(user, "address"):
            user.address = address
        user.save()
        messages.success(request, "Profile updated successfully!")
        return redirect("edit_userprofile")

    return render(request, "user_profile.html", {"user": user})

def change_password(request):
    if request.method == 'POST':
        current = request.POST.get('current_password')
        new1 = request.POST.get('new_password1')
        new2 = request.POST.get('new_password2')

        if not request.user.check_password(current):
            messages.error(request, "Current password is incorrect.")
            return redirect('edit_userprofile')
        if new1 != new2:
            messages.error(request, "New passwords do not match.")
            return redirect('edit_userprofile')

        request.user.set_password(new1)
        request.user.save()
        update_session_auth_hash(request, request.user)  # Keep user logged in
        messages.success(request, "Password updated successfully!")
        return redirect('edit_userprofile')
    return redirect('edit_userprofile')


@login_required(login_url="login")

def explore_restaurants(request):
    search = request.GET.get("search", "")
    location = request.GET.get("location", "all")
    cuisine = request.GET.get("cuisine", "all")
    rating = request.GET.get("rating", "all")

    restaurants = Restaurant.objects.all()

    if search:
        restaurants = restaurants.filter(
            Q(name__icontains=search)
            | Q(address__icontains=search)
            | Q(location__icontains=search)
            | Q(cuisine_type__icontains=search)
        )

    if location != "all":
        restaurants = restaurants.filter(location__iexact=location)
    if cuisine != "all":
        restaurants = restaurants.filter(cuisine_type__iexact=cuisine)
    if rating != "all":
        try:
            restaurants = restaurants.filter(average_rating__gte=float(rating))
        except ValueError:
            pass

    wishlist_ids = Wishlist.objects.filter(user=request.user).values_list("restaurant_id", flat=True)

    context = {
        "restaurants": restaurants,
        "locations": Restaurant.objects.values_list("location", flat=True).distinct(),
        "cuisines": Restaurant.objects.values_list("cuisine_type", flat=True).distinct(),
        "search": search,
        "selected_location": location,
        "selected_cuisine": cuisine,
        "selected_rating": rating,
        "wishlist_restaurant_ids": list(wishlist_ids),
    }
    return render(request, "homepage.html", context)


def restaurant_detail(request, id):
    restaurant = get_object_or_404(Restaurant, id=id)
    restaurant.update_average_rating()
    gallery = restaurant.images.all() if hasattr(restaurant, "images") else []
    open_now = None
    if getattr(restaurant, "opening_hours", None) and getattr(restaurant, "closing_hours", None):
        now = timezone.localtime().time()
        try:
            open_now = restaurant.opening_hours <= now <= restaurant.closing_hours
        except Exception:
            open_now = None
    return render(request, "restaurant_detail.html", {"restaurant": restaurant, "gallery": gallery, "open_now": open_now})


# -------------------------
# Wishlist
# -------------------------
@login_required(login_url="login")
@require_POST
def toggle_wishlist(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id)
    user = request.user
    item = Wishlist.objects.filter(user=user, restaurant=restaurant).first()
    referer = request.META.get("HTTP_REFERER") or reverse("user_homepage")

    if item:
        item.delete()
        messages.success(request, f'"{restaurant.name}" removed from wishlist.')
    else:
        Wishlist.objects.create(user=user, restaurant=restaurant)
        messages.success(request, f'"{restaurant.name}" added to wishlist.')

    return HttpResponseRedirect(referer)


@login_required(login_url="login")
def saved_rest(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related("restaurant")
    return render(request, "wishlist.html", {"wishlist_items": wishlist_items})


# -------------------------
# Book table
# -------------------------
@login_required(login_url="login")
def book_table(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id)
    tables = restaurant.tables.all().order_by("number")

    try:
        price_per_15 = Decimal(str(restaurant.price))
    except Exception:
        price_per_15 = Decimal("0.00")

    TIME_OPTIONS = [15, 30, 45, 60, 90]

    # ---------------------------------------------------------------------
    # POST: CREATE BOOKING
    # ---------------------------------------------------------------------
    if request.method == "POST":
        table_id = request.POST.get("table")
        booking_date = request.POST.get("date")
        booking_time = request.POST.get("time")
        duration = request.POST.get("duration")
        guests = request.POST.get("guests")

        name = request.POST.get("name") or request.user.get_full_name() or request.user.username
        email = request.POST.get("email") or getattr(request.user, "email", "")
        phone = request.POST.get("phone") or ""

        # Validate required
        if not all([table_id, booking_date, booking_time, duration, guests]):
            messages.error(request, "Please fill all required fields.")
            return redirect(reverse("book_table", args=[restaurant_id]))

        table = get_object_or_404(Table, id=table_id, restaurant=restaurant)

        # Validate numeric
        try:
            duration = int(duration)
            guests = int(guests)
        except ValueError:
            messages.error(request, "Invalid numeric values.")
            return redirect(reverse("book_table", args=[restaurant_id]))

        if duration not in TIME_OPTIONS:
            messages.error(request, "Invalid duration selected.")
            return redirect(reverse("book_table", args=[restaurant_id]))

        # ---------------------------------------------------------------------
        # BACKEND DOUBLE-BOOKING PROTECTION (crucial)
        # ---------------------------------------------------------------------
        start_dt = datetime.strptime(f"{booking_date} {booking_time}", "%Y-%m-%d %H:%M")
        end_dt = start_dt + timedelta(minutes=duration)

        existing = Booking.objects.filter(
            table=table,
            date=booking_date,
            status__in=["pending", "confirmed"]  # active bookings
        )

        for b in existing:
            b_start = datetime.combine(b.date, b.time)
            b_end = b_start + timedelta(minutes=b.duration)

            if start_dt < b_end and end_dt > b_start:
                messages.error(request, "This table is already booked for the selected date and time.")
                return redirect(reverse("book_table", args=[restaurant_id]))

        # ---------------------------------------------------------------------
        # PRICE CALCULATION
        # ---------------------------------------------------------------------
        price = (
            price_per_15 *
            (Decimal(duration) / Decimal(15)) *
            Decimal(guests)
        ).quantize(Decimal("0.01"))

        # ---------------------------------------------------------------------
        # CREATE BOOKING
        # ---------------------------------------------------------------------
        booking = Booking.objects.create(
            user=request.user,
            restaurant=restaurant,
            table=table,
            name=name,
            email=email,
            phone=phone,
            date=booking_date,
            time=booking_time,
            duration=duration,
            guests=guests,
            price=price,
            payment_status=Booking.PAYMENT_PENDING,
            status=Booking.STATUS_PENDING if hasattr(Booking, "STATUS_PENDING") else "pending",
        )

        # Store booking in session for next page
        request.session["booking_id"] = str(booking.booking_id)

        return redirect("booking_confirm", booking_id=booking.pk)

    # ---------------------------------------------------------------------
    # GET: RENDER PAGE
    # ---------------------------------------------------------------------
    # Serialize existing bookings to JSON for JS timeline
    bookings_qs = Booking.objects.filter(
        restaurant=restaurant,
        status__in=["pending", "confirmed"]
    )

    bookings_list = [
        {
            "table_id": b.table.id,
            "date": b.date.strftime("%Y-%m-%d"),
            "time": b.time.strftime("%H:%M")
        }
        for b in bookings_qs
    ]

    context = {
        "restaurant": restaurant,
        "tables": tables,
        "time_options": TIME_OPTIONS,
        "price_per_15": price_per_15,
        "bookings_json": json.dumps(bookings_list, cls=DjangoJSONEncoder),
        "today": date.today().isoformat(),
    }
    

    return render(request, "book_table_full.html", context)



# -------------------------
# Booking confirm + pay
# -------------------------
@login_required(login_url="login")
def booking_confirm(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    return render(request, "booking_confirm.html", {"booking": booking})


@login_required(login_url="login")
def booking_confirm_and_pay(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    amount_paise = int((booking.price or Decimal("0.00")) * 100)

    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={"amount": amount_paise, "currency": "INR"}
    )

    if not payment.razorpay_order_id:
        order = razorpay_client.order.create({
            "amount": amount_paise,
            "currency": "INR",
            "payment_capture": 1,
            "receipt": f"booking_{booking.pk}"
        })
        payment.razorpay_order_id = order.get("id")
        payment.amount = order.get("amount", amount_paise)
        payment.currency = order.get("currency", "INR")
        payment.status = Payment.STATUS_CREATED if hasattr(Payment, "STATUS_CREATED") else "created"
        payment.save()
    else:
        order = {"id": payment.razorpay_order_id, "amount": payment.amount, "currency": payment.currency}

    return render(
        request,
        "payment_page.html",
        {"booking": booking, "payment": payment, "order": order, "razorpay_key_id": settings.RAZORPAY_KEY_ID},
    )


# -------------------------
# Payment verification
# -------------------------
@csrf_exempt
def payment_verify(request):
    if request.method != "POST":
        return HttpResponseBadRequest("Invalid method")

    razorpay_order_id = request.POST.get("razorpay_order_id")
    razorpay_payment_id = request.POST.get("razorpay_payment_id")
    razorpay_signature = request.POST.get("razorpay_signature")
    booking_id = request.POST.get("booking_id")

    if not all([razorpay_order_id, razorpay_payment_id, razorpay_signature, booking_id]):
        return JsonResponse({"status": "error", "message": "Missing parameters"}, status=400)

    booking = get_object_or_404(Booking, pk=booking_id)
    payment = get_object_or_404(Payment, booking=booking)

    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature
        })
    except razorpay.errors.SignatureVerificationError:
        p = Payment.objects.filter(booking=booking, razorpay_order_id=razorpay_order_id).first()
        if p:
            p.status = Payment.STATUS_FAILED if hasattr(Payment, "STATUS_FAILED") else "failed"
            p.save()
        return JsonResponse({"status": "error", "message": "Signature verification failed"}, status=400)

    payment.razorpay_order_id = razorpay_order_id
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.status = Payment.STATUS_PAID if hasattr(Payment, "STATUS_PAID") else "paid"
    payment.paid_at = timezone.now()
    payment.save()

    booking.payment_status = Booking.PAYMENT_PAID
    booking.status = Booking.STATUS_CONFIRMED if hasattr(Booking, "STATUS_CONFIRMED") else booking.status
    booking.save()


    return JsonResponse({"status": "success", "payment_id": razorpay_payment_id, "qr_url": payment.qr_code.url if payment.qr_code else ""})


# -------------------------
# QR generator
# -------------------------
def generate_and_save_qr_for_payment(payment):
    booking = payment.booking
    payload = f"Booking:{booking.booking_id}|Payment:{payment.razorpay_payment_id or ''}"
    
    # Generate QR code
    img = qrcode.make(payload)
    
    # Save file
    filename = f"booking_{booking.booking_id}_payment_{payment.razorpay_payment_id or 'na'}.png"
    relative_path = f"qr_codes/{filename}"
    absolute_path = Path(settings.MEDIA_ROOT) / relative_path
    absolute_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(absolute_path)
    
    return relative_path


# -------------------------
# Payment success
# -------------------------
@login_required(login_url="login")
def payment_success(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    payment = getattr(booking, "payment", None)

    if not payment or payment.status != (Payment.STATUS_PAID if hasattr(Payment, "STATUS_PAID") else "paid"):
        return HttpResponseForbidden("Payment not completed.")

    # Generate QR if it doesn't exist yet
    if not payment.qr_code:
        qr_path = generate_and_save_qr_for_payment(payment)
        payment.qr_code.name = qr_path
        payment.save()

    return render(request, "payment_success.html", {"booking": booking, "payment": payment})

# -------------------------
# My / History bookings
# -------------------------
@login_required(login_url="login")
def my_bookings(request):
    bookings = Booking.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "my_bookings.html", {"bookings": bookings})


@login_required(login_url="login")
def booking_history(request):
    bookings = Booking.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "booking_history.html", {"bookings": bookings})


@login_required(login_url="login")
@require_POST
def cancel_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)
    
    # Only allow cancellation if payment is pending
    if booking.payment_status != Booking.PAYMENT_PAID:
        booking.status = Booking.STATUS_CANCELLED
        booking.payment_status = Booking.PAYMENT_PENDING  # Optional, to mark unpaid
        booking.save()

        # Also delete associated Payment object if exists
        Payment.objects.filter(booking=booking).delete()
        messages.success(request, "Booking cancelled successfully.")
    else:
        messages.error(request, "Paid bookings cannot be cancelled from here.")

    return redirect("my_bookings")

@login_required
def delete_booking_user(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, user=request.user)

    if request.method == "POST":
        if booking.status != "cancelled":
            messages.error(request, "You can only delete cancelled bookings.")
            return redirect("my_bookings")  # replace with your user's bookings page URL name

        # Delete associated payment if exists
        if hasattr(booking, 'payment') and booking.payment:
            booking.payment.delete()

        booking.delete()
        messages.success(request, "Booking deleted successfully.")

    return redirect("my_bookings")



@login_required
def user_reservations(request):
    user = request.user

    reservations = (
        Booking.objects
        .filter(user=user)
        .select_related("restaurant", "table")
        .order_by("-date", "-time")
    )

    formatted_reservations = []
    for r in reservations:

        # Get payment if it exists
        payment_obj = getattr(r, "payment", None)

        formatted_reservations.append({
            "id": r.id,
            "restaurant": r.restaurant,
            "table": r.table,
            "date": r.date,
            "time": r.time,
            "guests": r.guests,
            "status": r.status,

            # Payment fields
            "payment_status": r.payment_status,
            "payment_amount": payment_obj.amount if payment_obj else None,
            "payment_currency": payment_obj.currency if payment_obj else None,
            "razorpay_order_id": payment_obj.razorpay_order_id if payment_obj else None,
            "razorpay_payment_id": payment_obj.razorpay_payment_id if payment_obj else None,
            "paid_at": payment_obj.paid_at if payment_obj else None,

            # QR (payment QR)
            "qr_code": payment_obj.qr_code.url if (payment_obj and payment_obj.qr_code) else None,

            # Booking QR (your booking QR code)
            "booking_qr": r.qr_code.url if r.qr_code else None,
        })

    return render(request, "reservation.html", {
        "reservations": formatted_reservations
    })


@login_required
def cancel_reservation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)

    if booking.status == "cancelled":
        messages.info(request, "This reservation is already cancelled.")
        return redirect("user_reservations")

    booking.status = "cancelled"
    booking.save()

    messages.success(request, "Reservation cancelled successfully!")
    return redirect("user_reservations")


@login_required
def delete_reservation(request, booking_id):
    booking = get_object_or_404(Booking, id=booking_id, user=request.user)
    booking.delete()
    messages.success(request, "Reservation deleted successfully!")
    return redirect("user_reservations")



@login_required(login_url="login")
def get_available_tables(request):
    restaurant_id = request.GET.get('restaurant_id')
    date_val = request.GET.get('date')
    time_val = request.GET.get('time')
    duration_val = request.GET.get('duration')

    if not all([restaurant_id, date_val, time_val, duration_val]):
        return JsonResponse({'status': 'error', 'message': 'Missing parameters'}, status=400)

    try:
        restaurant = Restaurant.objects.get(id=restaurant_id)
        duration = int(duration_val)
        start_dt = datetime.strptime(f"{date_val} {time_val}", "%Y-%m-%d %H:%M")
        end_dt = start_dt + timedelta(minutes=duration)
        print(f"DEBUG: Requested - Date: {date_val}, Time: {time_val}, Duration: {duration}, Start: {start_dt}, End: {end_dt}")  # Debug
    except (ValueError, Restaurant.DoesNotExist) as e:
        print(f"DEBUG: Error parsing input - {e}")  # Debug
        return JsonResponse({'status': 'error', 'message': 'Invalid parameters'}, status=400)

    tables = restaurant.tables.all()
    result = []

    for table in tables:
        # Get existing bookings for this table on the date (only active ones)
        existing_bookings = Booking.objects.filter(
            table=table,
            date=date_val,
            status__in=['pending', 'confirmed']  # Only active bookings
        ).values('time', 'duration')
        print(f"DEBUG: Table {table.id} ({table.name}) - Existing bookings: {list(existing_bookings)}")  # Debug

        available = True
        next_time = None

        # Check for overlaps with each existing booking
        for b in existing_bookings:
            b_start = datetime.combine(datetime.strptime(date_val, "%Y-%m-%d"), b['time'])
            b_end = b_start + timedelta(minutes=b['duration'])
            print(f"DEBUG: Checking overlap - Existing: {b_start} to {b_end}, Requested: {start_dt} to {end_dt}")  # Debug

            # Standard overlap check: requested start < existing end AND requested end > existing start
            if start_dt < b_end and end_dt > b_start:
                available = False
                # Calculate next available time: round up to next 15-min slot after b_end
                next_mins = ((b_end.hour * 60 + b_end.minute + 14) // 15) * 15  # Round up
                if 600 <= next_mins <= (1320 - duration):  # Within 10:00-22:00 and fits duration
                    next_hh = str(next_mins // 60).zfill(2)
                    next_mm = str(next_mins % 60).zfill(2)
                    next_time = f"{next_hh}:{next_mm}"
                print(f"DEBUG: Overlap detected! Next time: {next_time}")  # Debug
                break  # Stop at first overlap for this table

        result.append({
            'table_id': table.id,
            'available': available,
            'next_time': next_time
        })
        print(f"DEBUG: Table {table.id} result - Available: {available}, Next: {next_time}")  # Debug

    print(f"DEBUG: Final result: {result}")  # Debug
    return JsonResponse({'status': 'ok', 'tables': result})


def add_review(request, restaurant_id):
    restaurant = get_object_or_404(Restaurant, id=restaurant_id)

    if request.method == "POST":
        rating = int(request.POST.get('rating'))
        comment = request.POST.get('comment')

        review = Review.objects.create(
            user=request.user,
            restaurant=restaurant,
            rating=rating,
            comment=comment
        )

        # Update restaurant average rating manually
        restaurant.update_average_rating()

        return redirect('restaurant_detail', id=restaurant.id)