from django.db import models
from django.contrib.auth.models import User


# =========================================================
# USER PROFILE
# =========================================================

class UserProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    aadhaar_number = models.CharField(
        max_length=12,
        unique=True
    )

    phone_number = models.CharField(
        max_length=10,
        unique=True
    )

    phone_verified = models.BooleanField(
        default=False
    )

    def __str__(self):
        return self.user.username


# =========================================================
# CHARGING STATION
# =========================================================

class ChargingStation(models.Model):

    name = models.CharField(
        max_length=100
    )

    location = models.CharField(
        max_length=200
    )

    car_slots = models.IntegerField(
        default=5
    )

    bike_slots = models.IntegerField(
        default=5
    )

    def __str__(self):
        return self.name


# =========================================================
# BOOKING
# =========================================================

class Booking(models.Model):

    VEHICLE_CHOICES = [
        ('Car', 'Car'),
        ('Bike', 'Bike'),
    ]

    CHARGING_CHOICES = [
        ('Fast Charging', 'Fast Charging'),
        ('Normal Charging', 'Normal Charging'),
    ]

    CABLE_CHOICES = [
        ('CCS2', 'CCS2'),
        ('Type 2 (AC)', 'Type 2 (AC)'),
        ('GB/T', 'GB/T'),
        ('Two-Wheeler Charger', 'Two-Wheeler Charger'),
    ]

    STATUS_CHOICES = [
        ('Booked', 'Booked'),
        ('Charging', 'Charging'),
        ('Completed', 'Completed'),
        ('Cancelled', 'Cancelled'),
    ]

    BATTERY_CHOICES = [
        (20, '20 kWh'),
        (30, '30 kWh'),
        (40, '40 kWh'),
        (50, '50 kWh'),
        (60, '60 kWh'),
        (80, '80 kWh'),
    ]

    CHARGING_PERCENTAGE_CHOICES = [
        (10, '10%'),
        (20, '20%'),
        (30, '30%'),
        (40, '40%'),
        (50, '50%'),
        (60, '60%'),
        (70, '70%'),
        (80, '80%'),
        (90, '90%'),
        (100, '100%'),
    ]

    booking_id = models.AutoField(
        primary_key=True
    )

    username = models.CharField(
        max_length=100
    )

    vehicle_type = models.CharField(
        max_length=20,
        choices=VEHICLE_CHOICES
    )

    vehicle_number = models.CharField(
        max_length=20
    )

    charging_type = models.CharField(
        max_length=20,
        choices=CHARGING_CHOICES
    )

    cable_type = models.CharField(
        max_length=30,
        choices=CABLE_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Booked'
    )

    station = models.ForeignKey(
        ChargingStation,
        on_delete=models.CASCADE
    )

    booking_date = models.DateField()

    booking_time = models.CharField(
        max_length=20
    )

    battery_capacity = models.IntegerField(
        choices=BATTERY_CHOICES,
        default=50
    )

    charging_percentage = models.IntegerField(
        choices=CHARGING_PERCENTAGE_CHOICES,
        default=50
    )

    energy_used = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    price_per_unit = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0
    )

    total_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    bill_file = models.FileField(
        upload_to='bills/',
        blank=True,
        null=True
    )

    def __str__(self):
        return f"{self.username} - {self.station.name}"


# =========================================================
# PAYMENT
# =========================================================

class Payment(models.Model):

    PAYMENT_METHOD_CHOICES = [
        ('UPI', 'UPI'),
        ('Bank Transfer', 'Bank Transfer'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Submitted', 'Submitted'),
        ('Paid', 'Paid'),
        ('Rejected', 'Rejected'),
    ]

    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name='payment'
    )

    payment_method = models.CharField(
        max_length=30,
        choices=PAYMENT_METHOD_CHOICES,
        default='UPI'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    transaction_id = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='Pending'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"Payment - EV{self.booking.booking_id:06d}"


# =========================================================
# FEEDBACK
# =========================================================

class Feedback(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    rating = models.IntegerField()

    message = models.TextField()

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return f"{self.user.username} - {self.rating} Stars"