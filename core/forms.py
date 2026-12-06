from django import forms
from halls.models import Hall, Location, Amenity


class HallForm(forms.ModelForm):
    amenities = forms.ModelMultipleChoiceField(
        queryset=Amenity.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    class Meta:
        model = Hall
        fields = [
            'name', 'location', 'hall_type', 'capacity_min', 'capacity_max',
            'base_price_weekday', 'base_price_weekend', 'hourly_rate',
            'cleaning_fee', 'security_deposit', 'gst_rate', 'parking_charge',
            'generator_charge', 'status', 'description', 'cancellation_policy',
            'event_types', 'amenities'
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Grand Royal Ballroom'}),
            'location': forms.Select(attrs={'class': 'form-control'}),
            'hall_type': forms.Select(attrs={'class': 'form-control'}),
            'capacity_min': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '50'}),
            'capacity_max': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '800'}),
            'base_price_weekday': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '100000'}),
            'base_price_weekend': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '150000'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '15000'}),
            'cleaning_fee': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '5000'}),
            'security_deposit': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '30000'}),
            'gst_rate': forms.NumberInput(attrs={'class': 'form-control', 'value': '18.00'}),
            'parking_charge': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '3000'}),
            'generator_charge': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '8000'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describe aesthetics, chandelier fixtures, stage, acoustic design...'}),
            'cancellation_policy': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Refund terms and timeline...'}),
            'event_types': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'wedding,reception,conference,birthday'}),
        }


class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ['name', 'address', 'city', 'state', 'pincode', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Branch / Complex Name e.g. Bandra West Campus'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Full street address...'}),
            'city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}),
            'state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '400050'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

