from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    otp = models.CharField(max_length=6, blank=True, null=True)
    otp_created_at = models.DateTimeField(blank=True, null=True)
    is_verified = models.BooleanField(default=False)
    
    ROLE_CHOICES = (
        ('customer', 'Customer'),
        ('seller', 'Seller'),
        ('admin','Admin')
    )
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='customer')


    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']  # keep username optional for login

    def __str__(self):
        return self.email
