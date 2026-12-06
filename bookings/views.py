from decimal import Decimal
import calendar
import datetime
import json
import uuid

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction, DatabaseError
from django.db.models import Q

from .models import Booking, Invoice
from .forms import BookingRequestForm
from .services import (
    resolve_booking_times,
    check_hall_availability,
    get_date_availability_summary,
    get_booking_effective_interval,
    calculate_hall_pricing,
)
from .conf import MAINTENANCE_BUFFER_MINUTES, PROVISIONAL_SLOT_TIMINGS
from halls.models import Hall, Organisation
from vendors.models import VendorEnquiry, Cart, CartItem


def _get_user_role(user):
    profile = getattr(user, 'profile', None)
    return profile.role if profile else None


def _can_manage_booking(user, booking):
    role = _get_user_role(user)
    if role == 'admin':
        return True
    if role == 'tenant_owner':
        return booking.hall.organisation.owner == user
    if role == 'tenant_manager':
        return booking.hall.organisation == user.profile.managed_organisation
    return False


def _can_view_booking(user, booking):
    return booking.customer == user or _can_manage_booking(user, booking)


def _get_bookable_hall_or_404(hall_pk):
    return get_object_or_404(
        Hall.objects.select_related('organisation', 'location').filter(
            status='published',
            organisation__status='active',
        ).filter(Q(location__isnull=True) | Q(location__is_active=True)),
        pk=hall_pk,
    )


def _validate_cart_for_checkout(user, cart):
    """
    Validates that the cart has an approved primary booking belonging to user,
    and all cart vendor items are accepted, match the booking's event_date,
    and (if hall is specified on enquiry) match the booking's hall.
    Returns (is_valid, error_message, hall_booking, cart_items_list).
    """
    hall_booking = cart.booking
    cart_items = list(cart.items.select_related('enquiry', 'enquiry__vendor', 'enquiry__package', 'enquiry__hall').all())

    if not hall_booking:
        return False, "A primary approved hall booking is required before checkout.", None, cart_items

    if hall_booking.customer != user:
        return False, "Invalid primary booking for your account.", None, cart_items

    if hall_booking.status != 'approved':
        return False, "Your primary hall booking must be approved before proceeding to checkout.", None, cart_items

    for item in cart_items:
        enq = item.enquiry
        if enq.customer != user:
            return False, "Cart contains an invalid vendor enquiry.", None, cart_items
        if enq.status != 'accepted':
            return False, f"Vendor quotation from {enq.vendor.business_name} is not in accepted status.", None, cart_items
        if enq.event_date != hall_booking.event_date:
            return False, (
                f"Vendor service from {enq.vendor.business_name} ({enq.event_date}) "
                f"does not match the booking event date ({hall_booking.event_date})."
            ), None, cart_items
        if enq.hall and enq.hall != hall_booking.hall:
            return False, (
                f"Vendor service from {enq.vendor.business_name} is for {enq.hall.name}, "
                f"which does not match {hall_booking.hall.name}."
            ), None, cart_items

    return True, None, hall_booking, cart_items


@login_required
def book_hall(request, hall_pk):
    hall = _get_bookable_hall_or_404(hall_pk)

    if _get_user_role(request.user) != 'customer':
        messages.error(request, "Only customer accounts can request hall bookings.")
        return redirect('halls:detail', pk=hall.pk)

    # Calendar Month/Year calculation
    today = datetime.date.today()
    try:
        cal_year = int(request.GET.get('year', today.year))
        cal_month = int(request.GET.get('month', today.month))
        if cal_month < 1 or cal_month > 12 or cal_year < 2020 or cal_year > 2040:
            cal_year, cal_month = today.year, today.month
    except (ValueError, TypeError):
        cal_year, cal_month = today.year, today.month

    # Prev / Next month computation
    if cal_month == 1:
        prev_month, prev_year = 12, cal_year - 1
    else:
        prev_month, prev_year = cal_month - 1, cal_year

    if cal_month == 12:
        next_month, next_year = 1, cal_year + 1
    else:
        next_month, next_year = cal_month + 1, cal_year

    month_name = calendar.month_name[cal_month]
    month_matrix = calendar.monthcalendar(cal_year, cal_month)

    # Precompute availability for every day of the month
    calendar_days_data = {}
    calendar_weeks = []
    for week in month_matrix:
        week_days = []
        for day_num in week:
            if day_num == 0:
                week_days.append(None)
            else:
                date_val = datetime.date(cal_year, cal_month, day_num)
                is_past = date_val < today
                if is_past:
                    day_info = {
                        'day': day_num,
                        'date_str': date_val.isoformat(),
                        'status': 'past',
                        'is_past': True,
                        'available_slots': [],
                    }
                else:
                    summary = get_date_availability_summary(hall, date_val)
                    day_info = {
                        'day': day_num,
                        'date_str': date_val.isoformat(),
                        'status': summary['status'],
                        'is_past': False,
                        'available_slots': summary['available_slots'],
                    }
                calendar_days_data[date_val.isoformat()] = day_info
                week_days.append(day_info)
        calendar_weeks.append(week_days)

    form = BookingRequestForm(request.POST or None, hall=hall)

    if request.method == 'POST' and form.is_valid():
        booking = form.save(commit=False)
        booking.customer = request.user
        booking.hall = hall

        # Assign resolved start and end times
        booking.start_time = form.cleaned_data.get('resolved_start_time')
        booking.end_time = form.cleaned_data.get('resolved_end_time')

        # Calculate accurate price using centralized pricing service
        pricing = calculate_hall_pricing(
            hall=hall,
            event_date=booking.event_date,
            slot=booking.slot,
            hours=booking.hours,
        )

        booking.hall_charge = pricing['hall_charge']
        booking.cleaning_fee = pricing['cleaning_fee']
        booking.security_deposit = pricing['security_deposit']
        booking.parking_charge = pricing['parking_charge']
        booking.gst_amount = pricing['gst_amount']
        booking.total_amount = pricing['total_amount']
        booking.status = 'pending'
        booking.save()

        # Automatically link this booking into the user's cart
        cart, _ = Cart.objects.get_or_create(customer=request.user)
        cart.booking = booking
        cart.save()

        messages.success(
            request,
            f"Booking request for {hall.name} submitted! Your requested slot is marked as Pending "
            f"and is strictly subject to venue management approval."
        )
        return redirect('bookings:my_bookings')

    return render(request, 'bookings/book_hall.html', {
        'hall': hall,
        'form': form,
        'cal_year': cal_year,
        'cal_month': cal_month,
        'month_name': month_name,
        'prev_year': prev_year,
        'prev_month': prev_month,
        'next_year': next_year,
        'next_month': next_month,
        'calendar_weeks': calendar_weeks,
        'calendar_days_json': json.dumps(calendar_days_data),
        'maintenance_buffer_minutes': MAINTENANCE_BUFFER_MINUTES,
    })


@login_required
def my_bookings(request):
    bookings_qs = Booking.objects.filter(customer=request.user).select_related('hall', 'hall__location').order_by('-created_at')
    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        bookings_qs = bookings_qs.filter(status=status_filter)

    return render(request, 'bookings/my_bookings.html', {
        'bookings': bookings_qs,
        'status_filter': status_filter,
    })


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(Booking.objects.select_related('hall', 'hall__location', 'hall__organisation', 'customer'), pk=pk)

    if not _can_view_booking(request.user, booking):
        messages.error(request, "Permission denied.")
        return redirect('bookings:my_bookings')

    # Linked vendor enquiries for same event date and venue
    linked_enquiries = VendorEnquiry.objects.filter(
        customer=booking.customer,
        event_date=booking.event_date
    ).select_related('vendor', 'package')

    invoice = getattr(booking, 'invoice', None)

    return render(request, 'bookings/booking_detail.html', {
        'booking': booking,
        'linked_enquiries': linked_enquiries,
        'invoice': invoice,
    })


@login_required
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk, customer=request.user)
    existing_invoice = getattr(booking, 'invoice', None)
    if existing_invoice and existing_invoice.payment_status == 'paid':
        messages.error(request, "Paid bookings cannot be cancelled.")
        return redirect('bookings:my_bookings')

    if booking.status in ['pending', 'approved']:
        booking.status = 'cancelled'
        booking.save()
        messages.info(request, f"Booking #{booking.id} has been cancelled.")
    else:
        messages.warning(request, f"Booking cannot be cancelled in its current state ({booking.status}).")
    return redirect('bookings:my_bookings')


# CART & CHECKOUT WORKFLOW

@login_required
def cart_view(request):
    cart, _ = Cart.objects.get_or_create(customer=request.user)
    cart_items = cart.items.select_related('enquiry', 'enquiry__vendor', 'enquiry__package').all()
    hall_booking = cart.booking

    # Accepted vendor quotations not yet added to cart
    unadded_quotes = VendorEnquiry.objects.filter(
        customer=request.user,
        status='accepted'
    ).exclude(
        cart_items__cart=cart
    )

    # Approved hall bookings that can be attached to cart
    available_bookings = Booking.objects.filter(
        customer=request.user,
        status='approved'
    ).exclude(id=hall_booking.id if hall_booking else 0)

    # Totals computation
    hall_subtotal = (hall_booking.hall_charge + hall_booking.cleaning_fee) if hall_booking else Decimal("0")
    hall_gst = hall_booking.gst_amount if hall_booking else Decimal("0")
    hall_security = hall_booking.security_deposit if hall_booking else Decimal("0")
    hall_parking = hall_booking.parking_charge if hall_booking else Decimal("0")
    hall_total = hall_booking.total_amount if hall_booking else Decimal("0")

    vendor_total = sum((item.enquiry.quoted_price or Decimal("0")) for item in cart_items)
    grand_total = hall_total + vendor_total

    return render(request, 'bookings/cart.html', {
        'cart': cart,
        'hall_booking': hall_booking,
        'cart_items': cart_items,
        'unadded_quotes': unadded_quotes,
        'available_bookings': available_bookings,
        'hall_subtotal': hall_subtotal,
        'hall_gst': hall_gst,
        'hall_security': hall_security,
        'hall_parking': hall_parking,
        'hall_total': hall_total,
        'vendor_total': vendor_total,
        'grand_total': grand_total,
    })


@login_required
def add_to_cart(request, enquiry_id):
    enquiry = get_object_or_404(VendorEnquiry, pk=enquiry_id, customer=request.user)
    if enquiry.status != 'accepted':
        messages.error(request, "Unresolved vendor enquiries cannot be booked or added to cart. Please accept quotation first.")
        return redirect('vendors:customer_enquiries')

    cart, _ = Cart.objects.get_or_create(customer=request.user)
    if cart.booking:
        if enquiry.event_date != cart.booking.event_date:
            messages.error(
                request,
                f"Cannot add {enquiry.vendor.business_name}: event date ({enquiry.event_date}) "
                f"does not match your selected hall booking date ({cart.booking.event_date})."
            )
            return redirect('bookings:cart')
        if enquiry.hall and enquiry.hall != cart.booking.hall:
            messages.error(
                request,
                f"Cannot add {enquiry.vendor.business_name}: enquiry is for {enquiry.hall.name}, "
                f"which does not match your selected hall ({cart.booking.hall.name})."
            )
            return redirect('bookings:cart')

    CartItem.objects.get_or_create(cart=cart, enquiry=enquiry)
    messages.success(request, f"{enquiry.vendor.business_name} service added to your event cart!")
    return redirect('bookings:cart')


@login_required
def remove_from_cart(request, item_id):
    cart = get_object_or_404(Cart, customer=request.user)
    item = get_object_or_404(CartItem, pk=item_id, cart=cart)
    item.delete()
    messages.info(request, "Service removed from cart.")
    return redirect('bookings:cart')


@login_required
def set_cart_booking(request, booking_id):
    booking = get_object_or_404(Booking, pk=booking_id, customer=request.user)
    if booking.status != 'approved':
        messages.error(request, "Only approved hall bookings can be selected for checkout.")
        return redirect('bookings:cart')
    cart, _ = Cart.objects.get_or_create(customer=request.user)
    cart.booking = booking
    cart.save()
    messages.success(request, f"Venue booking #{booking.id} set as primary cart booking.")
    return redirect('bookings:cart')


@login_required
def checkout(request):
    cart, _ = Cart.objects.get_or_create(customer=request.user)
    is_valid, error_msg, hall_booking, cart_items = _validate_cart_for_checkout(request.user, cart)

    if not is_valid:
        messages.warning(request, error_msg)
        return redirect('bookings:cart')

    hall_total = hall_booking.total_amount
    vendor_total = sum((item.enquiry.quoted_price or Decimal("0")) for item in cart_items)
    grand_total = hall_total + vendor_total

    return render(request, 'bookings/checkout.html', {
        'cart': cart,
        'hall_booking': hall_booking,
        'cart_items': cart_items,
        'hall_total': hall_total,
        'vendor_total': vendor_total,
        'grand_total': grand_total,
    })


@login_required
def payment_success(request):
    if request.method != 'POST':
        return redirect('bookings:cart')

    cart = get_object_or_404(Cart, customer=request.user)
    if cart.booking and cart.booking.customer == request.user:
        paid_invoice = Invoice.objects.filter(booking=cart.booking, payment_status='paid').first()
        if paid_invoice:
            messages.info(request, f"Invoice #{paid_invoice.invoice_number} has already been paid.")
            return redirect('bookings:invoice', pk=paid_invoice.pk)

    is_valid, error_msg, hall_booking, cart_items = _validate_cart_for_checkout(request.user, cart)

    if not is_valid:
        messages.error(request, error_msg)
        return redirect('bookings:cart')

    with transaction.atomic():
        existing_invoice = Invoice.objects.select_for_update().filter(booking=hall_booking).first()
        if existing_invoice and existing_invoice.payment_status == 'paid':
            messages.info(request, f"Invoice #{existing_invoice.invoice_number} has already been paid.")
            return redirect('bookings:invoice', pk=existing_invoice.pk)

        # Use the pricing values saved on the original Booking record
        hall_subtotal = (hall_booking.hall_charge or Decimal("0")) + (hall_booking.cleaning_fee or Decimal("0"))
        hall_gst = hall_booking.gst_amount or Decimal("0")
        hall_total = hall_booking.total_amount or Decimal("0")
        vendor_total = sum((item.enquiry.quoted_price or Decimal("0")) for item in cart_items)
        grand_total = hall_total + vendor_total

        if existing_invoice:
            invoice = existing_invoice
            invoice.subtotal = hall_subtotal
            invoice.gst_amount = hall_gst
            invoice.vendor_total = vendor_total
            invoice.grand_total = grand_total
            invoice.payment_status = 'paid'
            invoice.payment_date = timezone.now()
            invoice.save()
        else:
            invoice_num = f"INV-{timezone.now().year}-{str(uuid.uuid4())[:8].upper()}"
            invoice = Invoice.objects.create(
                booking=hall_booking,
                invoice_number=invoice_num,
                subtotal=hall_subtotal,
                gst_amount=hall_gst,
                vendor_total=vendor_total,
                grand_total=grand_total,
                payment_status='paid',
                payment_date=timezone.now(),
            )

        enquiries_paid = [item.enquiry for item in cart_items]
        invoice.vendor_enquiries.set(enquiries_paid)

        for enq in enquiries_paid:
            enq.status = 'booked'
            enq.save(update_fields=['status'])

    messages.success(request, f"Simulated Demo Payment Successful! Consolidated Invoice #{invoice.invoice_number} generated.")
    return redirect('bookings:invoice', pk=invoice.pk)


@login_required
def invoice_view(request, pk):
    invoice = get_object_or_404(
        Invoice.objects.select_related('booking', 'booking__hall', 'booking__hall__organisation', 'booking__customer', 'booking__hall__location'),
        pk=pk,
    )

    booking = invoice.booking
    if not _can_view_booking(request.user, booking):
        messages.error(request, "Permission denied to view this invoice.")
        return redirect('core:homepage')

    vendor_services = invoice.vendor_enquiries.select_related('vendor', 'package').all()

    return render(request, 'bookings/invoice.html', {
        'invoice': invoice,
        'booking': booking,
        'vendor_services': vendor_services,
    })


# TENANT / MANAGER BOOKING MANAGEMENT

@login_required
def tenant_booking_list(request):
    user = request.user
    role = user.profile.role

    if role == 'tenant_owner':
        orgs = Organisation.objects.filter(owner=user)
    elif role == 'tenant_manager':
        managed_org = user.profile.managed_organisation
        orgs = [managed_org] if managed_org else []
    else:
        messages.error(request, "Access restricted to venue management.")
        return redirect('accounts:dashboard')

    hall_ids = Hall.objects.filter(organisation__in=orgs).values_list('id', flat=True)
    bookings_qs = Booking.objects.filter(hall_id__in=hall_ids).select_related('customer', 'hall', 'hall__location').order_by('-created_at')

    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        bookings_qs = bookings_qs.filter(status=status_filter)

    return render(request, 'bookings/tenant_booking_list.html', {
        'bookings': bookings_qs,
        'status_filter': status_filter,
    })


@login_required
def approve_booking(request, pk):
    try:
        with transaction.atomic():
            booking = get_object_or_404(Booking, pk=pk)

            # Security verification
            if not _can_manage_booking(request.user, booking):
                messages.error(request, "Permission denied.")
                return redirect('bookings:tenant_bookings')

            if booking.status != 'pending':
                messages.error(request, f"Only pending bookings can be approved (current status: {booking.status}).")
                return redirect('bookings:tenant_bookings')

            # Ensure start_time and end_time are resolved if not already set
            if not booking.start_time or not booking.end_time:
                s_time, e_time = resolve_booking_times(booking.slot, booking.start_time, booking.hours)
                booking.start_time = s_time
                booking.end_time = e_time

            # Derive effective interval to check conflicts
            s_dt, e_dt = get_booking_effective_interval(booking)
            is_avail, conflict_reason = check_hall_availability(
                hall=booking.hall,
                event_date=booking.event_date,
                start_time=s_dt.time(),
                end_time=e_dt.time(),
                exclude_booking_id=booking.pk
            )

            if not is_avail:
                messages.error(
                    request,
                    f"Cannot approve Booking #{booking.id}: {conflict_reason} "
                    f"Another reservation has already been confirmed or violates the {MAINTENANCE_BUFFER_MINUTES}-minute maintenance buffer."
                )
                return redirect('bookings:tenant_bookings')

            booking.status = 'approved'
            booking.save()
            messages.success(request, f"Booking #{booking.id} for {booking.customer.get_full_name()} has been APPROVED!")

    except DatabaseError as e:
        messages.error(request, "Database busy or locked during approval. Please try again.")

    return redirect('bookings:tenant_bookings')


@login_required
def reject_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if not _can_manage_booking(request.user, booking):
        messages.error(request, "Permission denied.")
        return redirect('bookings:tenant_bookings')

    if booking.status != 'pending':
        messages.error(request, f"Only pending bookings can be rejected (current status: {booking.status}).")
        return redirect('bookings:tenant_bookings')

    if request.method == 'POST':
        reason = request.POST.get('rejection_reason', 'Venue unavailable for requested date.')
        booking.status = 'rejected'
        booking.rejection_reason = reason
        booking.save()
        messages.info(request, f"Booking #{booking.id} was rejected with reason provided.")
    return redirect('bookings:tenant_bookings')
