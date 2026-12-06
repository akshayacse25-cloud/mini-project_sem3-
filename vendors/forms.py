from django import forms
from .models import VendorProfile, ServicePackage, VendorEnquiry


class VendorProfileForm(forms.ModelForm):
    class Meta:
        model = VendorProfile
        fields = ['business_name', 'category', 'city', 'state', 'email', 'phone', 'description']
        widgets = {
            'business_name': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }


class ServicePackageForm(forms.ModelForm):
    class Meta:
        model = ServicePackage
        fields = ['title', 'category_unit', 'price', 'pricing_unit', 'description', 'is_active']
        fields = ['title', 'price', 'pricing_unit', 'description', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Package Title e.g. Royal Wedding Mandap'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 50000'}),
            'pricing_unit': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Items and services included in this package...'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class QuotationResponseForm(forms.ModelForm):
    class Meta:
        model = VendorEnquiry
        fields = ['quoted_price', 'quotation_note']
        widgets = {
            'quoted_price': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Total quoted price in ₹'}),
            'quotation_note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Terms, item breakdown, or customized package inclusions...'}),
        }

    def clean_quoted_price(self):
        price = self.cleaned_data.get('quoted_price')
        if price is None or price <= 0:
            raise forms.ValidationError("Quoted price must be greater than zero.")
        return price

