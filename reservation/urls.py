from django.urls import path
from . import views

urlpatterns = [

    # =========================
    # USER PAGES
    # =========================

    path(
        '',
        views.home,
        name='home'
    ),

    path(
        'login/',
        views.login_page,
        name='login'
    ),

    path(
        'register/',
        views.register_page,
        name='register'
    ),

    path(
        'logout/',
        views.logout_page,
        name='logout'
    ),

    path(
        'dashboard/',
        views.dashboard,
        name='dashboard'
    ),

    # =========================
    # BOOKING
    # =========================

    path(
        'booking/',
        views.booking,
        name='booking'
    ),

    path(
        'edit/<int:booking_id>/',
        views.edit_booking,
        name='edit_booking'
    ),

    path(
        'delete/<int:booking_id>/',
        views.delete_booking,
        name='delete_booking'
    ),

    path(
        'cancel/<int:booking_id>/',
        views.cancel_booking,
        name='cancel_booking'
    ),

    # =========================
    # PAYMENT
    # =========================

    path(
        'payment/<int:booking_id>/',
        views.payment_page,
        name='payment'
    ),

    path(
        'pay/<int:booking_id>/',
        views.pay_booking,
        name='pay_booking'
    ),

    # =========================
    # E-BILL
    # =========================

    path(
        'generate-bill/<int:booking_id>/',
        views.generate_bill,
        name='generate_bill'
    ),

    # =========================
    # CONTACT
    # =========================

    path(
        'contact-us/',
        views.contact_us,
        name='contact_us'
    ),

    # =========================
    # ADMIN
    # =========================

    path(
        'admin-login/',
        views.admin_login,
        name='admin_login'
    ),

    path(
        'admin-dashboard/',
        views.admin_dashboard,
        name='admin_dashboard'
    ),

    path(
        'start-charging/<int:booking_id>/',
        views.start_charging,
        name='start_charging'
    ),

    path(
        'complete-booking/<int:booking_id>/',
        views.complete_booking,
        name='complete_booking'
    ),

    path(
        'delete-booking/<int:booking_id>/',
        views.admin_delete_booking,
        name='admin_delete_booking'
    ),

    path(
        'verify-payment/<int:booking_id>/',
        views.verify_payment,
        name='verify_payment'
    ),

    path(
        'reject-payment/<int:booking_id>/',
        views.reject_payment,
        name='reject_payment'
    ),

    path(
        'admin-logout/',
        views.admin_logout,
        name='admin_logout'
    ),
]