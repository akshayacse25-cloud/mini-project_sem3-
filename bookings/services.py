import datetime
from decimal import Decimal, ROUND_HALF_UP
from .conf import MAINTENANCE_BUFFER_MINUTES, PROVISIONAL_SLOT_TIMINGS, DEFAULT_SLOT_START_TIMES
from .models import Booking


def round_currency(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_hall_pricing(hall, event_date=None, slot='full_day', hours=None, is_weekend_override=None):
    """
    Centralized pricing calculation for a hall booking or preview.
    Returns a dict with:
      hall_charge, cleaning_fee, taxable_base, gst_amount,
      security_deposit, parking_charge, total_amount
    """
    if is_weekend_override is not None:
        is_weekend = bool(is_weekend_override)
    elif event_date is not None:
        is_weekend = event_date.weekday() in [4, 5, 6]  # Fri, Sat, Sun
    else:
        is_weekend = False

    if slot == 'hourly':
        if not hours or int(hours) <= 0 or not hall.hourly_rate or hall.hourly_rate <= 0:
            raise ValueError("Hourly bookings require a positive duration and a valid hall hourly rate.")
        hall_charge = Decimal(hall.hourly_rate) * Decimal(int(hours))
    elif is_weekend:
        hall_charge = Decimal(hall.base_price_weekend or Decimal("0"))
    else:
        hall_charge = Decimal(hall.base_price_weekday or Decimal("0"))

    cleaning_fee = Decimal(hall.cleaning_fee or Decimal("0"))
    security_deposit = Decimal(hall.security_deposit or Decimal("0"))
    parking_charge = Decimal(hall.parking_charge or Decimal("0"))
    gst_rate = Decimal(hall.gst_rate if hall.gst_rate is not None else Decimal("18.00"))

    taxable_base = hall_charge + cleaning_fee
    gst_amount = round_currency(taxable_base * (gst_rate / Decimal("100")))
    total_amount = round_currency(taxable_base + gst_amount + security_deposit + parking_charge)

    return {
        'hall_charge': round_currency(hall_charge),
        'cleaning_fee': round_currency(cleaning_fee),
        'taxable_base': round_currency(taxable_base),
        'gst_amount': gst_amount,
        'security_deposit': round_currency(security_deposit),
        'parking_charge': round_currency(parking_charge),
        'total_amount': total_amount,
    }


def resolve_booking_times(slot, start_time=None, hours=None):
    """
    Given a slot type, optional start_time and hours, returns (start_time, end_time).
    If timings cannot be resolved or are invalid (including extending past midnight), returns (None, None).
    """
    if slot in PROVISIONAL_SLOT_TIMINGS:
        return PROVISIONAL_SLOT_TIMINGS[slot]
    
    if slot == 'hourly':
        if not start_time or not hours:
            return None, None
        try:
            hours_int = int(hours)
        except (TypeError, ValueError):
            return None, None
        if hours_int <= 0 or hours_int > 24:
            return None, None
        
        # Calculate end_time based on start_time + hours
        start_dt = datetime.datetime.combine(datetime.date.today(), start_time)
        end_dt = start_dt + datetime.timedelta(hours=hours_int)
        
        # Reject bookings that extend beyond midnight (do not truncate to 23:59)
        if end_dt.date() > start_dt.date():
            return None, None
        return start_time, end_dt.time()
    
    return None, None


def get_booking_effective_interval(booking):
    """
    Returns (start_dt, end_dt) as datetime objects for a given booking record.
    If booking has no specific start_time/end_time, uses slot or conservative whole-day fallback.
    """
    b_date = booking.event_date
    if booking.start_time and booking.end_time:
        s_time = booking.start_time
        e_time = booking.end_time
    elif booking.slot in PROVISIONAL_SLOT_TIMINGS:
        s_time, e_time = PROVISIONAL_SLOT_TIMINGS[booking.slot]
    elif booking.slot == 'hourly' and booking.hours and booking.start_time:
        _, e_time = resolve_booking_times('hourly', booking.start_time, booking.hours)
        s_time = booking.start_time
    else:
        # Conservative fallback: covers entire day so legacy approved bookings without times block full date
        s_time = datetime.time(0, 0)
        e_time = datetime.time(23, 59)
    
    start_dt = datetime.datetime.combine(b_date, s_time)
    end_dt = datetime.datetime.combine(b_date, e_time)
    return start_dt, end_dt


def check_hall_availability(hall, event_date, start_time, end_time, exclude_booking_id=None):
    """
    Checks if a proposed booking interval for a hall on event_date conflicts
    with any existing APPROVED bookings, accounting for MAINTENANCE_BUFFER_MINUTES.

    Returns:
        (is_available, conflict_reason)
    """
    proposed_start = datetime.datetime.combine(event_date, start_time)
    proposed_end = datetime.datetime.combine(event_date, end_time)

    if proposed_end <= proposed_start:
        return False, "Booking end time must be after start time."

    buffer_delta = datetime.timedelta(minutes=MAINTENANCE_BUFFER_MINUTES)

    # Approved bookings for this hall (only approved bookings block intervals)
    # Filter bookings within 1 day window around event_date to handle buffers across midnight
    approved_bookings = Booking.objects.filter(
        hall=hall,
        status='approved',
        event_date__range=[
            event_date - datetime.timedelta(days=1),
            event_date + datetime.timedelta(days=1)
        ]
    )
    if exclude_booking_id:
        approved_bookings = approved_bookings.exclude(pk=exclude_booking_id)

    for existing in approved_bookings:
        existing_start, existing_end = get_booking_effective_interval(existing)

        # Direct overlap check:
        # Two intervals [S1, E1) and [S2, E2) overlap if S1 < E2 and S2 < E1
        if proposed_start < existing_end and existing_start < proposed_end:
            return False, f"Conflicts directly with an approved reservation ({existing.get_slot_display()})."

        # Maintenance buffer check:
        # If proposed booking is AFTER existing booking:
        if proposed_start >= existing_end:
            separation = proposed_start - existing_end
            if separation < buffer_delta:
                mins_left = int(separation.total_seconds() // 60)
                return False, (
                    f"Insufficient maintenance buffer after an approved reservation ({existing.get_slot_display()}). "
                    f"Required: {MAINTENANCE_BUFFER_MINUTES} mins, available: {mins_left} mins."
                )

        # If proposed booking is BEFORE existing booking:
        if proposed_end <= existing_start:
            separation = existing_start - proposed_end
            if separation < buffer_delta:
                mins_left = int(separation.total_seconds() // 60)
                return False, (
                    f"Insufficient maintenance buffer before an approved reservation ({existing.get_slot_display()}). "
                    f"Required: {MAINTENANCE_BUFFER_MINUTES} mins, available: {mins_left} mins."
                )

    return True, None


def get_date_availability_summary(hall, date_obj):
    """
    Summarizes availability for a given date for the hall:
    Returns dict:
      {
        'status': 'available' | 'partial' | 'booked',
        'available_slots': ['morning', 'evening', 'hourly'],
        'approved_count': int
      }
    """
    # Check standard slots
    approved_bookings = Booking.objects.filter(
        hall=hall,
        status='approved',
        event_date__range=[
            date_obj - datetime.timedelta(days=1),
            date_obj + datetime.timedelta(days=1)
        ]
    )

    if not approved_bookings.exists():
        return {
            'status': 'available',
            'available_slots': ['full_day', 'morning', 'evening', 'hourly'],
            'approved_count': 0
        }

    available_slots = []
    # Test full day
    fd_s, fd_e = PROVISIONAL_SLOT_TIMINGS['full_day']
    fd_avail, _ = check_hall_availability(hall, date_obj, fd_s, fd_e)
    if fd_avail:
        available_slots.append('full_day')

    # Test morning
    m_s, m_e = PROVISIONAL_SLOT_TIMINGS['morning']
    m_avail, _ = check_hall_availability(hall, date_obj, m_s, m_e)
    if m_avail:
        available_slots.append('morning')

    # Test evening
    e_s, e_e = PROVISIONAL_SLOT_TIMINGS['evening']
    e_avail, _ = check_hall_availability(hall, date_obj, e_s, e_e)
    if e_avail:
        available_slots.append('evening')

    # If any slot is available, hourly is also potentially available
    if m_avail or e_avail or fd_avail:
        available_slots.append('hourly')

    if len(available_slots) == 0:
        status = 'booked'
    elif 'full_day' in available_slots:
        status = 'available'
    else:
        status = 'partial'

    return {
        'status': status,
        'available_slots': available_slots,
        'approved_count': approved_bookings.filter(event_date=date_obj).count()
    }

