from django.db import models
from django.conf import settings
from accounts.models import User
from django.utils import timezone
from django.db.models import Avg
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver


class Restaurant(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='restaurants')
    name = models.CharField(max_length=100)
    address = models.TextField()
    phone_number = models.CharField(max_length=15)
    description = models.TextField(blank=True, null=True)
    location = models.TextField(max_length=50, null=True)
    opening_hours = models.TimeField()
    closing_hours = models.TimeField()
    cuisine_type = models.CharField(max_length=15, choices=(('veg','Vegetarian'),('non-veg','Non-Vegetarian'),('veg-nonveg', 'Veg and Non-Veg')))
    website_link = models.URLField(blank=True, null=True)
    map_location_link = models.URLField(max_length=2000,blank=True, null=True)
    price = models.FloatField(default=0.0)

    cover_image = models.ImageField(upload_to='restaurant/cover_images/', null=True, blank=True)
    restaurant_image = models.ImageField(upload_to='restaurant/images/', null=True, blank=True)
    menu_image = models.ImageField(upload_to='restaurant/menus/', null=True, blank=True)
    floor_plan = models.ImageField(upload_to='restaurant/floor_plans/', null=True, blank=True)

    total_seats = models.PositiveIntegerField(default=0)
    average_rating = models.FloatField(default=0.0)  # will be updated manually
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

    def update_average_rating(self):
        """Recalculate average rating from reviews."""
        # Use the related_name 'reviews' defined in Review model
        avg = self.reviews.aggregate(avg_rating=Avg('rating'))['avg_rating'] or 0.0
        self.average_rating = avg
        self.save()
        return self.average_rating



class RestaurantImage(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="restaurant_gallery/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image of {self.restaurant.name}"

class Table(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='tables')
    number = models.IntegerField()
    name = models.CharField(max_length=50, blank=True, null=True)
    seats = models.IntegerField()
    status = models.CharField(
        max_length=20,
        choices=[('available','Available'), ('reserved','Reserved'), ('occupied','Occupied')],
        default='available'
    )

    def __str__(self):
        return self.name if self.name else f"Table {self.number}"
    
class AdminMessage(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_admin_messages')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_admin_messages')
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)
    emailed = models.BooleanField(default=False)

    def __str__(self):
        return f"From {self.sender.username} to {self.recipient.username}"
    
class Message(models.Model):
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owner_sent_messages'
    )
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='owner_received_messages'
    )
    text = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    seen = models.BooleanField(default=False)
    emailed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.sender} → {self.recipient}: {self.text[:20]}"