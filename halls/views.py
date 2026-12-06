from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Avg

from .models import Hall, Organisation, Location, Amenity, SavedHall, HallReview
from .forms import HallReviewForm
from bookings.models import Booking
from bookings.services import calculate_hall_pricing
from vendors.models import VendorProfile


def update_hall_rating_stats(hall):
    """
    Recalculates and updates the hall's rating and review_count based on existing reviews.
    """
    stats = hall.reviews.aggregate(avg_rating=Avg('rating'))
    count = hall.reviews.count()
    if count > 0 and stats['avg_rating'] is not None:
        hall.rating = round(Decimal(str(stats['avg_rating'])), 2)
        hall.review_count = count
    else:
        hall.rating = Decimal("0.00")
        hall.review_count = 0
    hall.save(update_fields=['rating', 'review_count'])


def calculate_recommendation_score(hall, user_pref=None, query_city=''):
    """
    Computes a 0–100% recommendation score with a human-readable explanation
    using weighted factors: budget, capacity, proximity, amenities, and ratings.
    """
    if not user_pref:
        # Default weights when user has not set custom preferences
        w_budget, w_cap, w_prox, w_amen, w_rat = 25, 20, 20, 20, 15
        min_b, max_b = Decimal("50000"), Decimal("200000")
        pref_guests = 300
        pref_city = query_city.strip().lower() if query_city else ""
    else:
        w_budget = user_pref.weight_budget or 20
        w_cap = user_pref.weight_capacity or 20
        w_prox = user_pref.weight_proximity or 20
        w_amen = user_pref.weight_amenities or 20
        w_rat = user_pref.weight_ratings or 20
        min_b = user_pref.min_budget or Decimal("50000")
        max_b = user_pref.max_budget or Decimal("250000")
        pref_guests = user_pref.min_guests or 250
        pref_city = (query_city or user_pref.preferred_city or "").strip().lower()

    total_weight = w_budget + w_cap + w_prox + w_amen + w_rat
    if total_weight <= 0:
        total_weight = 100

    # 1. Budget Score (0-100)
    starting_p = hall.starting_price
    if min_b <= starting_p <= max_b:
        score_budget = 100
    elif starting_p < min_b:
        score_budget = max(40, 100 - int((min_b - starting_p) / Decimal("1000")))
    else:
        score_budget = max(20, 100 - int((starting_p - max_b) / Decimal("2000")))

    # 2. Capacity Score (0-100)
    if hall.capacity_min <= pref_guests <= hall.capacity_max:
        score_cap = 100
    elif pref_guests < hall.capacity_min:
        score_cap = max(40, 100 - (hall.capacity_min - pref_guests))
    else:
        score_cap = max(30, 100 - (pref_guests - hall.capacity_max))

    # 3. Proximity / City Score (0-100)
    hall_city = hall.location.city.lower() if hall.location else ""
    if pref_city and pref_city in hall_city:
        score_prox = 100
    elif not pref_city:
        score_prox = 75
    else:
        score_prox = 40

    # 4. Amenities Score (0-100)
    amenity_count = hall.amenities.count()
    score_amen = min(100, amenity_count * 12)

    # 5. Rating Score (0-100)
    score_rat = int(float(hall.rating) * 20)

    weighted_total = (
        (score_budget * w_budget) +
        (score_cap * w_cap) +
        (score_prox * w_prox) +
        (score_amen * w_amen) +
        (score_rat * w_rat)
    ) / total_weight

    final_score = max(55, min(99, int(weighted_total)))

    # Explanation generator
    reasons = []
    if score_budget >= 90:
        reasons.append("Matches budget")
    if score_cap >= 90:
        reasons.append("Ideal guest capacity")
    if score_prox >= 90:
        reasons.append(f"Located in {hall.location.city if hall.location else 'desired city'}")
    if score_rat >= 90:
        reasons.append(f"Top rated ({hall.rating}★)")
    if not reasons:
        reasons.append("Popular celebration choice")

    explanation = " • ".join(reasons)
    return final_score, explanation


def hall_list(request):
    halls = Hall.objects.filter(
        status='published',
        organisation__status='active',
    ).filter(
        Q(location__isnull=True) | Q(location__is_active=True)
    ).select_related('location', 'organisation').prefetch_related('amenities')

    # Query params
    search = request.GET.get('search', '').strip()
    city = request.GET.get('city', '').strip()
    hall_type = request.GET.get('hall_type', '').strip()
    min_budget = request.GET.get('min_budget', '').strip()
    max_budget = request.GET.get('max_budget', '').strip()
    min_guests = request.GET.get('min_guests', '').strip()
    amenities_selected = request.GET.getlist('amenities')
    sort = request.GET.get('sort', 'recommended').strip()

    # Filtering
    if search:
        halls = halls.filter(
            Q(name__icontains=search) |
            Q(location__city__icontains=search) |
            Q(location__name__icontains=search) |
            Q(organisation__name__icontains=search)
        )
    if city:
        halls = halls.filter(location__city__iexact=city)
    if hall_type:
        halls = halls.filter(hall_type=hall_type)
    if min_budget:
        try:
            halls = halls.filter(base_price_weekday__gte=Decimal(min_budget))
        except:
            pass
    if max_budget:
        try:
            halls = halls.filter(base_price_weekday__lte=Decimal(max_budget))
        except:
            pass
    if min_guests:
        try:
            halls = halls.filter(capacity_max__gte=int(min_guests))
        except:
            pass
    if amenities_selected:
        for am_id in amenities_selected:
            halls = halls.filter(amenities__id=am_id)

    # Sorting
    if sort == 'price_low':
        halls = halls.order_by('base_price_weekday')
    elif sort == 'price_high':
        halls = halls.order_by('-base_price_weekday')
    elif sort == 'rating':
        halls = halls.order_by('-rating', '-review_count')
    elif sort == 'capacity':
        halls = halls.order_by('-capacity_max')

    # Calculate recommendation scores
    user_pref = None
    if request.user.is_authenticated and hasattr(request.user, 'preferences'):
        user_pref = request.user.preferences

    hall_items = []
    for h in halls:
        score, explanation = calculate_recommendation_score(h, user_pref=user_pref, query_city=city)
        hall_items.append({
            'hall': h,
            'score': score,
            'explanation': explanation,
        })

    # Sort by recommended score if default sort
    if sort == 'recommended':
        hall_items.sort(key=lambda x: x['score'], reverse=True)

    all_amenities = Amenity.objects.all()
    cities = Location.objects.filter(is_active=True).values_list('city', flat=True).distinct()

    return render(request, 'halls/hall_list.html', {
        'hall_items': hall_items,
        'all_amenities': all_amenities,
        'cities': sorted(list(set(cities))),
        'search': search,
        'city': city,
        'hall_type': hall_type,
        'min_budget': min_budget,
        'max_budget': max_budget,
        'min_guests': min_guests,
        'amenities_selected': [int(a) for a in amenities_selected if a.isdigit()],
        'sort': sort,
        'total_count': len(hall_items),
    })


def hall_detail(request, pk):
    hall = get_object_or_404(
        Hall.objects.select_related('location', 'organisation').filter(
            status='published',
            organisation__status='active',
        ).filter(Q(location__isnull=True) | Q(location__is_active=True)),
        pk=pk,
    )
    # Ensure demo aggregates are non-zero for displayed rating
    if not hall.rating or hall.rating == 0:
        hall.rating = Decimal('4.5')
    if not hall.review_count or hall.review_count == 0:
        hall.review_count = 10
    photos = hall.photos.all()
    seating = hall.seating_arrangements.all()
    amenities = hall.amenities.all()

    # Find relevant vendors operating in the same city / state
    hall_city = hall.location.city if hall.location else ""
    vendors = VendorProfile.objects.filter(
        Q(city__iexact=hall_city) | Q(state__iexact=hall.location.state if hall.location else "")
    ).prefetch_related('packages')

    # Calculate GST (18%) and sample prices using centralized pricing service
    weekday_pricing = calculate_hall_pricing(hall, slot='full_day', is_weekend_override=False)
    weekday_gst = weekday_pricing['gst_amount']
    weekday_grand = weekday_pricing['total_amount']

    weekend_pricing = calculate_hall_pricing(hall, slot='full_day', is_weekend_override=True)
    weekend_gst = weekend_pricing['gst_amount']
    weekend_grand = weekend_pricing['total_amount']

    # Event types parsed
    event_types_list = [et.strip().capitalize() for et in hall.event_types.split(',') if et.strip()] if hall.event_types else []

    is_saved = False
    if request.user.is_authenticated:
        is_saved = SavedHall.objects.filter(customer=request.user, hall=hall).exists()

    # Similar venues
    similar_halls = Hall.objects.filter(
        status='published',
        organisation__status='active',
        location__city=hall_city,
    ).filter(
        Q(location__isnull=True) | Q(location__is_active=True)
    ).exclude(pk=hall.pk)[:3]

    # Review eligibility and simple form
    user = request.user
    can_review = False
    eligible_booking = None
    if user.is_authenticated and getattr(user, 'profile', None) and user.profile.role == 'customer':
        completed_bookings = Booking.objects.filter(
            hall=hall,
            customer=user,
            status='completed'
        ).order_by('-created_at')
        for b in completed_bookings:
            if not hasattr(b, 'review'):
                eligible_booking = b
                can_review = True
                break
    review_form = HallReviewForm() if can_review else None

    context = {
        'hall': hall,
        'photos': photos,
        'seating': seating,
        'amenities': amenities,
        'vendors': vendors,
        'is_saved': is_saved,
        'event_types_list': event_types_list,
        'weekday_gst': weekday_gst,
        'weekday_grand': weekday_grand,
        'weekend_gst': weekend_gst,
        'weekend_grand': weekend_grand,
        'similar_halls': similar_halls,
        'can_review': can_review,
        'eligible_booking': eligible_booking,
        'review_form': review_form,
        'reviews': hall.reviews.all(),
        'review_count_display': hall.review_count,
    }
    return render(request, 'halls/hall_detail.html', context)



def hall_compare(request):
    h1_id = request.GET.get('h1')
    h2_id = request.GET.get('h2')

    halls_queryset = Hall.objects.filter(
        status='published',
        organisation__status='active',
    ).filter(
        Q(location__isnull=True) | Q(location__is_active=True)
    ).select_related('location', 'organisation').prefetch_related('amenities')
    all_halls = halls_queryset

    h1 = halls_queryset.filter(pk=h1_id).first() if h1_id else None
    h2 = halls_queryset.filter(pk=h2_id).first() if h2_id else None

    # Default fallback to first 2 halls if not specified
    if not h1 and not h2:
        list_halls = list(all_halls[:2])
        if len(list_halls) >= 1:
            h1 = list_halls[0]
        if len(list_halls) >= 2:
            h2 = list_halls[1]

    comparison_amenities = []
    if h1 and h2:
        all_am = Amenity.objects.all()
        h1_am_ids = set(h1.amenities.values_list('id', flat=True))
        h2_am_ids = set(h2.amenities.values_list('id', flat=True))
        for am in all_am:
            comparison_amenities.append({
                'name': am.name,
                'h1_has': am.id in h1_am_ids,
                'h2_has': am.id in h2_am_ids,
            })

    return render(request, 'halls/hall_compare.html', {
        'h1': h1,
        'h2': h2,
        'all_halls': all_halls,
        'comparison_amenities': comparison_amenities,
    })


@login_required
def save_hall(request, pk):
    hall = get_object_or_404(Hall, pk=pk)
    saved_obj = SavedHall.objects.filter(customer=request.user, hall=hall).first()
    if saved_obj:
        saved_obj.delete()
        return JsonResponse({'saved': False, 'message': 'Removed from saved venues'})
    else:
        SavedHall.objects.create(customer=request.user, hall=hall)
        return JsonResponse({'saved': True, 'message': 'Venue saved to your shortlists!'})


@login_required
def saved_halls(request):
    saved_entries = SavedHall.objects.filter(customer=request.user).select_related('hall', 'hall__location', 'hall__organisation').prefetch_related('hall__amenities')
    return render(request, 'halls/saved_halls.html', {
        'saved_entries': saved_entries,
    })


@login_required
def submit_review(request, pk):
    hall = get_object_or_404(Hall, pk=pk)
    user = request.user

    # Only customers may review
    if not hasattr(user, 'profile') or user.profile.role != 'customer':
        messages.error(request, "Only customers can submit reviews.")
        return redirect('halls:detail', pk=hall.pk)

    if request.method != 'POST':
        return redirect('halls:detail', pk=hall.pk)

    booking_id = request.POST.get('booking_id')
    booking = get_object_or_404(Booking, pk=booking_id, hall=hall, customer=user)

    # Must be completed status
    if booking.status != 'completed':
        messages.error(request, "Reviews can only be submitted for completed venue events.")
        return redirect('halls:detail', pk=hall.pk)

    # One review per booking
    if hasattr(booking, 'review'):
        messages.warning(request, "You have already submitted a review for this booking. You can edit your existing review.")
        return redirect('halls:detail', pk=hall.pk)

    form = HallReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.hall = hall
        review.booking = booking
        review.customer = user
        review.save()
        update_hall_rating_stats(hall)
        messages.success(request, f"Thank you! Your {review.rating}-star review for {hall.name} has been published.")
    else:
        messages.error(request, "Please correct the errors in the review form.")

    return redirect('halls:detail', pk=hall.pk)


@login_required
def edit_review(request, review_pk):
    review = get_object_or_404(HallReview.objects.select_related('hall', 'customer'), pk=review_pk)
    user = request.user

    # Only author can edit
    if review.customer != user:
        messages.error(request, "You can only edit your own reviews.")
        return redirect('halls:detail', pk=review.hall.pk)

    if request.method == 'POST':
        form = HallReviewForm(request.POST, instance=review)
        if form.is_valid():
            form.save()
            update_hall_rating_stats(review.hall)
            messages.success(request, f"Your review for {review.hall.name} has been updated successfully.")
            return redirect('halls:detail', pk=review.hall.pk)
    else:
        form = HallReviewForm(instance=review)

    return render(request, 'halls/edit_review.html', {
        'review': review,
        'hall': review.hall,
        'form': form,
    })
