from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponse
from django.core.files.base import ContentFile
from django.core.mail import EmailMessage
from django.contrib import messages

from .models import ChargingStation, Booking, Feedback, UserProfile, Payment

from decimal import Decimal
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import random


# =========================================================
# CONSTANTS
# =========================================================

ACTIVE_STATUSES = ["Booked", "Charging"]

TIME_SLOTS = [
    "09:00 AM",
    "10:00 AM",
    "11:00 AM",
    "12:00 PM",
    "01:00 PM",
    "02:00 PM",
    "03:00 PM",
    "04:00 PM",
    "05:00 PM",
    "06:00 PM",
    "07:00 PM",
]


# =========================================================
# HOME
# =========================================================

def home(request):
    return render(request, "home.html")


# =========================================================
# LOGIN
# =========================================================

def login_page(request):

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            return redirect("dashboard")

        return render(
            request,
            "login.html",
            {
                "error": "Invalid username or password."
            }
        )

    return render(request, "login.html")


# =========================================================
# LOGOUT
# =========================================================

@login_required
def logout_page(request):

    logout(request)

    return redirect("home")


# =========================================================
# REGISTER + OTP
# =========================================================

def register_page(request):

    error = ""
    success = ""
    otp_sent = False
    otp_verified = request.session.get("otp_verified", False)
    otp_message = ""

    name = request.session.get("reg_name", "")
    email = request.session.get("reg_email", "")
    aadhaar = request.session.get("reg_aadhaar", "")
    phone = request.session.get("reg_phone", "")

    if request.method == "POST":

        action = request.POST.get("action")

        # -------------------------------------------------
        # SEND OTP
        # -------------------------------------------------

        if action == "send_otp":

            name = request.POST.get("name", "").strip()
            email = request.POST.get("email", "").strip()
            aadhaar = request.POST.get("aadhaar", "").strip()
            phone = request.POST.get("phone", "").strip()

            if not name or not email or not aadhaar or not phone:

                error = "Please fill all fields."

            elif not aadhaar.isdigit() or len(aadhaar) != 12:

                error = "Aadhaar number must contain exactly 12 digits."

            elif not phone.isdigit() or len(phone) != 10:

                error = "Phone number must contain exactly 10 digits."

            elif User.objects.filter(username=name).exists():

                error = "An account with this name already exists."

            elif User.objects.filter(email=email).exists():

                error = "This email is already registered."

            elif UserProfile.objects.filter(aadhaar_number=aadhaar).exists():

                error = "This Aadhaar number is already registered."

            elif UserProfile.objects.filter(phone_number=phone).exists():

                error = "This phone number is already registered."

            else:

                otp = str(random.randint(100000, 999999))

                request.session["reg_name"] = name
                request.session["reg_email"] = email
                request.session["reg_aadhaar"] = aadhaar
                request.session["reg_phone"] = phone
                request.session["registration_otp"] = otp
                request.session["otp_verified"] = False

                otp_sent = True

                # College project demo OTP
                otp_message = (
                    f"For this college-project demo, your OTP is: {otp}"
                )

        # -------------------------------------------------
        # VERIFY OTP
        # -------------------------------------------------

        elif action == "verify_otp":

            entered_otp = request.POST.get("otp", "").strip()

            saved_otp = request.session.get(
                "registration_otp"
            )

            otp_sent = True

            name = request.session.get("reg_name", "")
            email = request.session.get("reg_email", "")
            aadhaar = request.session.get("reg_aadhaar", "")
            phone = request.session.get("reg_phone", "")

            if saved_otp and entered_otp == saved_otp:

                request.session["otp_verified"] = True

                otp_verified = True

                success = "Phone number verified successfully!"

            else:

                error = "Invalid OTP. Please try again."

        # -------------------------------------------------
        # CREATE ACCOUNT
        # -------------------------------------------------

        elif action == "create_account":

            if not request.session.get("otp_verified"):

                error = "Please verify your phone number first."

            else:

                password = request.POST.get("password", "")
                confirm_password = request.POST.get(
                    "confirm_password",
                    ""
                )

                name = request.session.get("reg_name", "")
                email = request.session.get("reg_email", "")
                aadhaar = request.session.get("reg_aadhaar", "")
                phone = request.session.get("reg_phone", "")

                if len(password) < 8:

                    error = "Password must contain at least 8 characters."

                elif password != confirm_password:

                    error = "Passwords do not match."

                elif User.objects.filter(username=name).exists():

                    error = "An account with this name already exists."

                elif User.objects.filter(email=email).exists():

                    error = "This email is already registered."

                else:

                    user = User.objects.create_user(
                        username=name,
                        email=email,
                        password=password
                    )

                    UserProfile.objects.create(
                        user=user,
                        aadhaar_number=aadhaar,
                        phone_number=phone,
                        phone_verified=True
                    )

                    request.session.pop("reg_name", None)
                    request.session.pop("reg_email", None)
                    request.session.pop("reg_aadhaar", None)
                    request.session.pop("reg_phone", None)
                    request.session.pop("registration_otp", None)
                    request.session.pop("otp_verified", None)

                    messages.success(
                        request,
                        "Account created successfully! Please login."
                    )

                    return redirect("login")

    return render(
        request,
        "register.html",
        {
            "error": error,
            "success": success,
            "otp_sent": otp_sent,
            "otp_verified": otp_verified,
            "otp_message": otp_message,
            "name": name,
            "email": email,
            "aadhaar": aadhaar,
            "phone": phone,
        }
    )


# =========================================================
# DASHBOARD
# =========================================================

@login_required
def dashboard(request):

    username = request.user.username

    bookings = Booking.objects.filter(
        username=username
    ).order_by("-booking_id")

    total_bookings = bookings.count()

    total_stations = ChargingStation.objects.count()

    total_car_slots = sum(
        station.car_slots
        for station in ChargingStation.objects.all()
    )

    total_bike_slots = sum(
        station.bike_slots
        for station in ChargingStation.objects.all()
    )

    active_car_bookings = Booking.objects.filter(
        vehicle_type="Car",
        status__in=ACTIVE_STATUSES
    ).count()

    active_bike_bookings = Booking.objects.filter(
        vehicle_type="Bike",
        status__in=ACTIVE_STATUSES
    ).count()

    available_car_slots = max(
        total_car_slots - active_car_bookings,
        0
    )

    available_bike_slots = max(
        total_bike_slots - active_bike_bookings,
        0
    )

    context = {
        "bookings": bookings,
        "total_bookings": total_bookings,
        "total_stations": total_stations,
        "available_car_slots": available_car_slots,
        "available_bike_slots": available_bike_slots,
    }

    return render(
        request,
        "dashboard.html",
        context
    )


# =========================================================
# BOOKING
# =========================================================

@login_required
def booking(request):

    stations = ChargingStation.objects.all()

    if request.method == "POST":

        vehicle_type = request.POST.get(
            "vehicle_type"
        )

        vehicle_number = request.POST.get(
            "vehicle_number",
            ""
        ).strip()

        charging_type = request.POST.get(
            "charging_type"
        )

        cable_type = request.POST.get(
            "cable_type"
        )

        station_id = request.POST.get(
            "station"
        )

        booking_date = request.POST.get(
            "booking_date"
        )

        booking_time = request.POST.get(
            "booking_time"
        )

        battery_capacity = request.POST.get(
            "battery_capacity"
        )

        charging_percentage = request.POST.get(
            "charging_percentage"
        )

        if not all([
            vehicle_type,
            vehicle_number,
            charging_type,
            cable_type,
            station_id,
            booking_date,
            booking_time,
            battery_capacity,
            charging_percentage
        ]):

            return render(
                request,
                "booking.html",
                {
                    "stations": stations,
                    "error": "Please fill all fields."
                }
            )

        station = get_object_or_404(
            ChargingStation,
            id=station_id
        )

        battery_capacity = int(
            battery_capacity
        )

        charging_percentage = int(
            charging_percentage
        )

        # -----------------------------------------------
        # SLOT AVAILABILITY
        # -----------------------------------------------

        active_count = Booking.objects.filter(
            station=station,
            vehicle_type=vehicle_type,
            booking_date=booking_date,
            booking_time=booking_time,
            status__in=ACTIVE_STATUSES
        ).count()

        if vehicle_type == "Car":

            if active_count >= station.car_slots:

                return render(
                    request,
                    "booking.html",
                    {
                        "stations": stations,
                        "error": "No car slot available for this station, date and time."
                    }
                )

        elif vehicle_type == "Bike":

            if active_count >= station.bike_slots:

                return render(
                    request,
                    "booking.html",
                    {
                        "stations": stations,
                        "error": "No bike slot available for this station, date and time."
                    }
                )

        # -----------------------------------------------
        # ENERGY + PRICE
        # -----------------------------------------------

        energy_used = (
            Decimal(battery_capacity)
            * Decimal(charging_percentage)
            / Decimal(100)
        )

        if charging_type == "Fast Charging":

            price_per_unit = Decimal("15")

        else:

            price_per_unit = Decimal("10")

        total_amount = (
            energy_used
            * price_per_unit
        )

        # -----------------------------------------------
        # CREATE BOOKING
        # -----------------------------------------------

        new_booking = Booking.objects.create(

            username=request.user.username,

            vehicle_type=vehicle_type,

            vehicle_number=vehicle_number,

            charging_type=charging_type,

            cable_type=cable_type,

            station=station,

            booking_date=booking_date,

            booking_time=booking_time,

            battery_capacity=battery_capacity,

            charging_percentage=charging_percentage,

            energy_used=energy_used,

            price_per_unit=price_per_unit,

            total_amount=total_amount,

            status="Booked"
        )

        # -----------------------------------------------
        # CREATE PAYMENT
        # -----------------------------------------------

        Payment.objects.create(

            booking=new_booking,

            amount=total_amount,

            status="Pending"
        )

        return redirect(
            "payment",
            booking_id=new_booking.booking_id
        )

    return render(
        request,
        "booking.html",
        {
            "stations": stations
        }
    )


# =========================================================
# EDIT BOOKING
# =========================================================

@login_required
def edit_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        username=request.user.username
    )

    if booking.status != "Booked":

        messages.error(
            request,
            "Only booked reservations can be edited."
        )

        return redirect("dashboard")

    stations = ChargingStation.objects.all()

    if request.method == "POST":

        vehicle_type = request.POST.get(
            "vehicle_type"
        )

        vehicle_number = request.POST.get(
            "vehicle_number",
            ""
        ).strip()

        charging_type = request.POST.get(
            "charging_type"
        )

        cable_type = request.POST.get(
            "cable_type"
        )

        station_id = request.POST.get(
            "station"
        )

        booking_date = request.POST.get(
            "booking_date"
        )

        booking_time = request.POST.get(
            "booking_time"
        )

        battery_capacity = int(
            request.POST.get(
                "battery_capacity"
            )
        )

        charging_percentage = int(
            request.POST.get(
                "charging_percentage"
            )
        )

        station = get_object_or_404(
            ChargingStation,
            id=station_id
        )

        active_count = Booking.objects.filter(
            station=station,
            vehicle_type=vehicle_type,
            booking_date=booking_date,
            booking_time=booking_time,
            status__in=ACTIVE_STATUSES
        ).exclude(
            booking_id=booking.booking_id
        ).count()

        if vehicle_type == "Car":

            if active_count >= station.car_slots:

                return render(
                    request,
                    "edit_booking.html",
                    {
                        "booking": booking,
                        "stations": stations,
                        "error": "No car slot available."
                    }
                )

        else:

            if active_count >= station.bike_slots:

                return render(
                    request,
                    "edit_booking.html",
                    {
                        "booking": booking,
                        "stations": stations,
                        "error": "No bike slot available."
                    }
                )

        energy_used = (
            Decimal(battery_capacity)
            * Decimal(charging_percentage)
            / Decimal(100)
        )

        if charging_type == "Fast Charging":

            price_per_unit = Decimal("15")

        else:

            price_per_unit = Decimal("10")

        total_amount = (
            energy_used
            * price_per_unit
        )

        booking.vehicle_type = vehicle_type
        booking.vehicle_number = vehicle_number
        booking.charging_type = charging_type
        booking.cable_type = cable_type
        booking.station = station
        booking.booking_date = booking_date
        booking.booking_time = booking_time
        booking.battery_capacity = battery_capacity
        booking.charging_percentage = charging_percentage
        booking.energy_used = energy_used
        booking.price_per_unit = price_per_unit
        booking.total_amount = total_amount

        booking.save()

        payment, created = Payment.objects.get_or_create(
            booking=booking
        )

        payment.amount = total_amount

        if payment.status != "Paid":

            payment.status = "Pending"

        payment.save()

        return redirect(
            "payment",
            booking_id=booking.booking_id
        )

    return render(
        request,
        "edit_booking.html",
        {
            "booking": booking,
            "stations": stations
        }
    )


# =========================================================
# DELETE BOOKING
# =========================================================

@login_required
def delete_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        username=request.user.username
    )

    booking.delete()

    messages.success(
        request,
        "Booking deleted successfully."
    )

    return redirect("dashboard")


# =========================================================
# CANCEL BOOKING
# =========================================================

@login_required
def cancel_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        username=request.user.username
    )

    if booking.status in ["Booked", "Charging"]:

        booking.status = "Cancelled"
        booking.save()

        try:

            payment = booking.payment

            if payment.status != "Paid":

                payment.status = "Rejected"
                payment.save()

        except Payment.DoesNotExist:

            pass

        messages.success(
            request,
            "Booking cancelled successfully."
        )

    return redirect("dashboard")


# =========================================================
# PAYMENT PAGE
# =========================================================

@login_required
def payment_page(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        username=request.user.username
    )

    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={
            "amount": booking.total_amount,
            "status": "Pending"
        }
    )

    if request.method == "POST":

        payment_method = request.POST.get(
            "payment_method"
        )

        transaction_id = request.POST.get(
            "transaction_id",
            ""
        ).strip()

        if not payment_method or not transaction_id:

            return render(
                request,
                "payment.html",
                {
                    "booking": booking,
                    "payment": payment,
                    "error": "Please enter payment method and transaction ID."
                }
            )

        payment.payment_method = payment_method
        payment.transaction_id = transaction_id
        payment.amount = booking.total_amount
        payment.status = "Submitted"

        payment.save()

        messages.success(
            request,
            "Payment submitted successfully. Waiting for admin verification."
        )

        return redirect("dashboard")

    return render(
        request,
        "payment.html",
        {
            "booking": booking,
            "payment": payment
        }
    )


# =========================================================
# PAY BOOKING
# =========================================================

@login_required
def pay_booking(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id,
        username=request.user.username
    )

    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={
            "amount": booking.total_amount,
            "status": "Pending"
        }
    )

    if payment.status == "Paid":

        messages.info(
            request,
            "This booking has already been paid."
        )

        return redirect("dashboard")

    return redirect(
        "payment",
        booking_id=booking.booking_id
    )


# =========================================================
# GENERATE BILL IMAGE + EMAIL
# =========================================================

@login_required
def generate_bill(request, booking_id):

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    # -----------------------------------------------
    # PAYMENT CHECK
    # -----------------------------------------------

    try:

        payment = booking.payment

    except Payment.DoesNotExist:

        messages.error(
            request,
            "Payment record not found."
        )

        return redirect("dashboard")

    if payment.status != "Paid":

        messages.error(
            request,
            "Bill can be generated only after payment is verified."
        )

        return redirect("dashboard")

    # -----------------------------------------------
    # GET USER EMAIL
    # -----------------------------------------------

    user = User.objects.filter(
        username=booking.username
    ).first()

    if not user or not user.email:

        messages.error(
            request,
            "User email address is not available."
        )

        return redirect("dashboard")

    # -----------------------------------------------
    # CREATE BILL IMAGE
    # -----------------------------------------------

    width = 1200
    height = 1250

    image = Image.new(
        "RGB",
        (width, height),
        "white"
    )

    draw = ImageDraw.Draw(image)

    try:

        title_font = ImageFont.truetype(
            "arial.ttf",
            42
        )

        heading_font = ImageFont.truetype(
            "arialbd.ttf",
            28
        )

        normal_font = ImageFont.truetype(
            "arial.ttf",
            24
        )

        bold_font = ImageFont.truetype(
            "arialbd.ttf",
            24
        )

    except:

        title_font = ImageFont.load_default()
        heading_font = ImageFont.load_default()
        normal_font = ImageFont.load_default()
        bold_font = ImageFont.load_default()

    # -----------------------------------------------
    # HEADER
    # -----------------------------------------------

    draw.text(
        (350, 50),
        "ARS EV CHARGING SYSTEM",
        fill="black",
        font=title_font
    )

    draw.text(
        (480, 115),
        "E-CHARGING BILL",
        fill="black",
        font=heading_font
    )

    draw.line(
        (80, 170, 1120, 170),
        fill="black",
        width=3
    )

    # -----------------------------------------------
    # BOOKING DETAILS
    # -----------------------------------------------

    y = 220

    details = [

        (
            "Booking ID",
            f"EV{booking.booking_id:06d}"
        ),

        (
            "Customer",
            booking.username
        ),

        (
            "Email",
            user.email
        ),

        (
            "Vehicle Type",
            booking.vehicle_type
        ),

        (
            "Vehicle Number",
            booking.vehicle_number
        ),

        (
            "Charging Type",
            booking.charging_type
        ),

        (
            "Cable Type",
            booking.cable_type
        ),

        (
            "Station",
            booking.station.name
        ),

        (
            "Location",
            booking.station.location
        ),

        (
            "Date",
            str(booking.booking_date)
        ),

        (
            "Time",
            booking.booking_time
        ),

        (
            "Battery Capacity",
            f"{booking.battery_capacity} kWh"
        ),

        (
            "Charging Level",
            f"{booking.charging_percentage}%"
        ),

        (
            "Energy Used",
            f"{booking.energy_used} kWh"
        ),

        (
            "Price / Unit",
            f"₹{booking.price_per_unit}"
        ),

        (
            "Payment Status",
            "PAID"
        ),
    ]

    for label, value in details:

        draw.text(
            (120, y),
            f"{label}:",
            fill="black",
            font=bold_font
        )

        draw.text(
            (420, y),
            str(value),
            fill="black",
            font=normal_font
        )

        y += 50

    # -----------------------------------------------
    # TOTAL
    # -----------------------------------------------

    draw.line(
        (80, y + 10, 1120, y + 10),
        fill="black",
        width=3
    )

    y += 55

    draw.text(
        (120, y),
        "TOTAL AMOUNT:",
        fill="black",
        font=heading_font
    )

    draw.text(
        (700, y),
        f"₹{booking.total_amount}",
        fill="black",
        font=heading_font
    )

    # -----------------------------------------------
    # FOOTER
    # -----------------------------------------------

    draw.text(
        (330, 1120),
        "Thank you for using ARS EV Charging System!",
        fill="black",
        font=normal_font
    )

    draw.text(
        (450, 1170),
        "Developed by ASR",
        fill="black",
        font=normal_font
    )

    # -----------------------------------------------
    # SAVE IMAGE IN MEMORY
    # -----------------------------------------------

    image_buffer = BytesIO()

    image.save(
        image_buffer,
        format="PNG"
    )

    image_bytes = image_buffer.getvalue()

    # -----------------------------------------------
    # SAVE BILL IMAGE TO DATABASE
    # -----------------------------------------------

    bill_filename = (
        f"EV{booking.booking_id:06d}_bill.png"
    )

    booking.bill_file.save(
        bill_filename,
        ContentFile(image_bytes),
        save=True
    )

    # -----------------------------------------------
    # SEND EMAIL
    # -----------------------------------------------

    subject = (
        "EV Charging Bill - ARS EV Charging System"
    )

    message = f"""
Dear {booking.username},

Thank you for using ARS EV Charging System.

Your EV charging session has been completed successfully.

Booking ID: EV{booking.booking_id:06d}
Station: {booking.station.name}
Vehicle: {booking.vehicle_type}
Vehicle Number: {booking.vehicle_number}
Charging Type: {booking.charging_type}
Energy Used: {booking.energy_used} kWh
Total Amount: ₹{booking.total_amount}

Please find your charging bill attached with this email.

Thank you for choosing ARS EV Charging System.

Regards,
ARS EV Charging System
Developed by ASR
"""

    email = EmailMessage(
        subject=subject,
        body=message,
        to=[user.email]
    )

    email.attach(
        bill_filename,
        image_bytes,
        "image/png"
    )

    try:

        email.send(
            fail_silently=False
        )

        messages.success(
            request,
            f"Bill generated and sent successfully to {user.email}."
        )

    except Exception as e:

        messages.warning(
            request,
            f"Bill generated, but email could not be sent. Please check email settings."
        )

    # -----------------------------------------------
    # SHOW BILL IMAGE IN BROWSER
    # -----------------------------------------------

    response = HttpResponse(
        image_bytes,
        content_type="image/png"
    )

    response["Content-Disposition"] = (
        f'inline; filename="{bill_filename}"'
    )

    return response


# =========================================================
# ADMIN LOGIN
# =========================================================

def admin_login(request):

    if request.method == "POST":

        username = request.POST.get(
            "username"
        )

        password = request.POST.get(
            "password"
        )

        if username == "admin" and password == "admin123":

            request.session["admin_logged_in"] = True

            return redirect(
                "admin_dashboard"
            )

        return render(
            request,
            "admin_login.html",
            {
                "error": "Invalid admin username or password."
            }
        )

    return render(
        request,
        "admin_login.html"
    )


# =========================================================
# ADMIN DASHBOARD
# =========================================================

def admin_dashboard(request):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    bookings = Booking.objects.all().order_by(
        "-booking_id"
    )

    total_bookings = bookings.count()

    total_revenue = Payment.objects.filter(
        status="Paid"
    ).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")

    total_bills = Booking.objects.exclude(
        bill_file=""
    ).count()

    submitted_payments = Payment.objects.filter(
        status="Submitted"
    ).count()

    paid_payments = Payment.objects.filter(
        status="Paid"
    ).count()

    context = {

        "bookings": bookings,

        "total_bookings": total_bookings,

        "total_revenue": total_revenue,

        "total_bills": total_bills,

        "submitted_payments": submitted_payments,

        "paid_payments": paid_payments,
    }

    return render(
        request,
        "admin_dashboard.html",
        context
    )


# =========================================================
# START CHARGING
# =========================================================

def start_charging(request, booking_id):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    try:

        payment = booking.payment

    except Payment.DoesNotExist:

        messages.error(
            request,
            "Payment record not found."
        )

        return redirect("admin_dashboard")

    if payment.status != "Paid":

        messages.error(
            request,
            "Payment must be verified before charging."
        )

        return redirect("admin_dashboard")

    booking.status = "Charging"

    booking.save()

    messages.success(
        request,
        "Charging started successfully."
    )

    return redirect(
        "admin_dashboard"
    )


# =========================================================
# COMPLETE BOOKING
# =========================================================

def complete_booking(request, booking_id):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    booking.status = "Completed"

    booking.save()

    messages.success(
        request,
        "Charging completed successfully."
    )

    return redirect(
        "admin_dashboard"
    )


# =========================================================
# ADMIN DELETE BOOKING
# =========================================================

def admin_delete_booking(request, booking_id):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    booking.delete()

    messages.success(
        request,
        "Booking deleted successfully."
    )

    return redirect(
        "admin_dashboard"
    )


# =========================================================
# VERIFY PAYMENT
# =========================================================

def verify_payment(request, booking_id):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={
            "amount": booking.total_amount
        }
    )

    payment.status = "Paid"
    payment.amount = booking.total_amount

    payment.save()

    messages.success(
        request,
        f"Payment for EV{booking.booking_id:06d} verified successfully."
    )

    return redirect(
        "admin_dashboard"
    )


# =========================================================
# REJECT PAYMENT
# =========================================================

def reject_payment(request, booking_id):

    if not request.session.get(
        "admin_logged_in"
    ):

        return redirect("admin_login")

    booking = get_object_or_404(
        Booking,
        booking_id=booking_id
    )

    payment, created = Payment.objects.get_or_create(
        booking=booking,
        defaults={
            "amount": booking.total_amount
        }
    )

    payment.status = "Rejected"

    payment.save()

    messages.warning(
        request,
        f"Payment for EV{booking.booking_id:06d} was rejected."
    )

    return redirect(
        "admin_dashboard"
    )


# =========================================================
# ADMIN LOGOUT
# =========================================================

def admin_logout(request):

    request.session["admin_logged_in"] = False

    return redirect(
        "admin_login"
    )


# =========================================================
# AVERAGE RATING
# =========================================================

def calculate_average_rating():

    total_rating = Feedback.objects.aggregate(
        total=Sum("rating")
    )["total"]

    count = Feedback.objects.count()

    if not count:

        return 0

    return round(
        total_rating / count,
        1
    )


# =========================================================
# CONTACT US + FEEDBACK
# =========================================================

@login_required
def contact_us(request):

    if request.method == "POST":

        rating = request.POST.get(
            "rating"
        )

        feedback_message = request.POST.get(
            "message",
            ""
        ).strip()

        if not rating or not feedback_message:

            messages.error(
                request,
                "Please provide a rating and feedback."
            )

        else:

            Feedback.objects.update_or_create(

                user=request.user,

                defaults={
                    "rating": int(rating),
                    "message": feedback_message
                }
            )

            messages.success(
                request,
                "Thank you for your feedback!"
            )

            return redirect(
                "contact_us"
            )

    feedbacks = Feedback.objects.all().order_by(
        "-created_at"
    )

    average_rating = calculate_average_rating()

    return render(
        request,
        "contact_us.html",
        {
            "feedbacks": feedbacks,
            "average_rating": average_rating
        }
    )