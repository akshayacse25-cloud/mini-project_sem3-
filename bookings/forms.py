import datetime
from django import forms
from .models import Booking
from .services import resolve_booking_times, check_hall_availability


class BookingRequestForm(forms.ModelForm):
    event_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'type': 'date',
            'class': 'form-control',
            'min': datetime.date.today().isoformat(),
            'id': 'id_event_date',
        }),
        label="Event Date"
    )
    start_time = forms.TimeField(
        required=False,
        widget=forms.TimeInput(attrs={
            'type': 'time',
            'class': 'form-control',
            'id': 'id_start_time',
        }),
        label="Start Time (for hourly booking)"
    )

    def __init__(self, *args, hall=None, **kwargs):
        self.hall = hall
        super().__init__(*args, **kwargs)

    class Meta:
        model = Booking
        fields = ['event_date', 'event_type', 'slot', 'guest_count', 'start_time', 'hours', 'special_requirements']
        widgets = {
            'event_type': forms.Select(attrs={'class': 'form-control'}),
            'slot': forms.Select(attrs={'class': 'form-control', 'id': 'booking_slot'}),
            'guest_count': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 350', 'min': 1}),
            'hours': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Hours (if hourly slot)', 'min': 1, 'max': 24, 'id': 'booking_hours'}),
            'special_requirements': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'e.g. Stage arrangement, AV technician needed, dietary restrictions...'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        event_date = cleaned_data.get('event_date')
        slot = cleaned_data.get('slot')
        start_time = cleaned_data.get('start_time')
        hours = cleaned_data.get('hours')
        guest_count = cleaned_data.get('guest_count')

        if guest_count is not None:
            if guest_count <= 0:
                self.add_error('guest_count', "Guest count must be a positive integer.")
            elif self.hall:
                if self.hall.capacity_min and self.hall.capacity_min > 0 and guest_count < self.hall.capacity_min:
                    self.add_error('guest_count', f"Guest count must be at least {self.hall.capacity_min} for this hall.")
                if self.hall.capacity_max and self.hall.capacity_max > 0 and guest_count > self.hall.capacity_max:
                    self.add_error('guest_count', f"Guest count cannot exceed {self.hall.capacity_max} for this hall.")

        if not event_date or not slot:
            return cleaned_data

        if event_date < datetime.date.today():
            self.add_error('event_date', "Event date cannot be in the past.")

        if slot == 'hourly':
            if self.hall and (not self.hall.hourly_rate or self.hall.hourly_rate <= 0):
                raise forms.ValidationError("Hourly bookings are not available for this hall because no hourly rate is configured.")
            if not start_time:
                self.add_error('start_time', "Please specify a starting time for hourly bookings.")
            if not hours or hours <= 0:
                self.add_error('hours', "Please specify a positive duration in hours.")
            elif hours > 24:
                self.add_error('hours', "Hourly booking duration cannot exceed 24 hours.")

        calc_start, calc_end = resolve_booking_times(slot, start_time, hours)
        if slot == 'hourly' and start_time and hours and 0 < hours <= 24 and (not calc_start or not calc_end):
            self.add_error('hours', "Hourly bookings cannot extend beyond midnight.")

        cleaned_data['resolved_start_time'] = calc_start
        cleaned_data['resolved_end_time'] = calc_end

        if calc_start and calc_end and self.hall:
            is_avail, conflict_reason = check_hall_availability(
                hall=self.hall,
                event_date=event_date,
                start_time=calc_start,
                end_time=calc_end,
                exclude_booking_id=self.instance.pk if self.instance else None
            )
            if not is_avail:
                raise forms.ValidationError(
                    f"Selected schedule is unavailable: {conflict_reason} Please select an alternative date, slot, or time."
                )

        return cleaned_data


