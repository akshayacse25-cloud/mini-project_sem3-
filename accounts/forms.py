from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Profile, CustomerPreference
from halls.models import Organisation
from vendors.models import VendorProfile


class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter your email address',
            'class': 'form-control',
            'autocomplete': 'username',
            'autofocus': True,
        }),
        label="Email or Username"
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'form-control',
            'autocomplete': 'current-password',
        }),
        label="Password"
    )


class CustomerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'name@example.com'}))
    phone = forms.CharField(max_length=20, required=False, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone']

    def clean_email(self):
        email = self.cleaned_data.get('email').strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email']
        user.username = email
        user.email = email
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = 'customer'
            profile.phone = self.cleaned_data.get('phone', '')
            profile.save()
            user.profile = profile
            CustomerPreference.objects.get_or_create(customer=user)
        return user


class VendorRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'vendor@business.com'}))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}))
    business_name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Royal Decorators & Events'}))
    category = forms.ChoiceField(
        choices=VendorProfile.CATEGORY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    city = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}))
    state = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}))
    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell clients about your services, experience, and specialty...'})
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'business_name', 'category', 'city', 'state', 'description']

    def clean_email(self):
        email = self.cleaned_data.get('email').strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email']
        user.username = email
        user.email = email
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = 'vendor'
            profile.phone = self.cleaned_data.get('phone', '')
            profile.city = self.cleaned_data.get('city', '')
            profile.state = self.cleaned_data.get('state', '')
            profile.save()

            VendorProfile.objects.create(
                user=user,
                business_name=self.cleaned_data['business_name'],
                category=self.cleaned_data['category'],
                description=self.cleaned_data.get('description', ''),
                city=self.cleaned_data['city'],
                state=self.cleaned_data['state'],
                email=email,
                phone=self.cleaned_data['phone'],
                is_verified=True,
                rating=5.0,
                review_count=1,
            )
        return user


class TenantOwnerRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'owner@grandpalace.com'}))
    phone = forms.CharField(max_length=20, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+91 98765 43210'}))
    organisation_name = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Grand Palace Hospitality'}))
    organisation_description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Overview of your venues and hospitality portfolio...'})
    )
    city = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'City'}))
    state = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'State'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['first_name', 'last_name', 'email', 'phone', 'organisation_name', 'city', 'state', 'organisation_description']

    def clean_email(self):
        email = self.cleaned_data.get('email').strip().lower()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email']
        user.username = email
        user.email = email
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = 'tenant_owner'
            profile.phone = self.cleaned_data.get('phone', '')
            profile.city = self.cleaned_data.get('city', '')
            profile.state = self.cleaned_data.get('state', '')
            profile.save()

            Organisation.objects.create(
                owner=user,
                name=self.cleaned_data['organisation_name'],
                description=self.cleaned_data.get('organisation_description', ''),
                email=email,
                phone=self.cleaned_data['phone'],
                status='active',
                plan='starter',
            )
        return user


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name = forms.CharField(max_length=50, widget=forms.TextInput(attrs={'class': 'form-control'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = Profile
        fields = ['phone', 'city', 'state', 'notification_email', 'notification_sms']
        widgets = {
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'notification_email': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'notification_sms': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class CustomerPreferenceForm(forms.ModelForm):
    class Meta:
        model = CustomerPreference
        exclude = ['customer']
        widgets = {
            'preferred_city': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Mumbai'}),
            'preferred_state': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Maharashtra'}),
            'min_budget': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '50000'}),
            'max_budget': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '300000'}),
            'min_guests': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '100'}),
            'max_guests': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '800'}),
            'preferred_hall_type': forms.Select(attrs={'class': 'form-control'}),
            'weight_budget': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'weight_capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'weight_proximity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'weight_amenities': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'weight_ratings': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
        }

