from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser.
    Includes additional fields for phone number, address, role, and business ID.
    """
    first_login = models.BooleanField(default=True)
    phone_number = models.CharField(
        max_length=15, 
        blank=True, 
        null=True, 
        help_text="User's contact phone number, e.g., +919876543210"
    )
    address = models.TextField(
        blank=True, 
        null=True, 
        help_text="User's physical address"
    )
    
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('restaurant_owner', 'Restaurant Owner'),
        ('admin','Admin')
    )
    role = models.CharField(
        max_length=20, 
        choices=ROLE_CHOICES, 
        default='customer', # Default role can be set here
        help_text="Role of the user: 'customer' or 'restaurant_owner' or 'admin"
    )

    licence_num = models.CharField(
        max_length=100, 
        blank=True, 
        null=True, 
        help_text="Unique business licence number for restaurant owners"
    )

    def __str__(self):
        """Returns the username of the user."""
        return self.username