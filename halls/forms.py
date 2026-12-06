from django import forms
from .models import HallReview


class HallReviewForm(forms.ModelForm):
    rating = forms.ChoiceField(
        choices=HallReview.RATING_CHOICES,
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_review_rating'}),
        label="Star Rating *"
    )
    title = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. Magnificent wedding experience & stellar hospitality',
            'id': 'id_review_title'
        }),
        label="Review Title"
    )
    content = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Share your authentic experience regarding hall ambiance, lighting, cleanliness, staff support and guest amenities...',
            'id': 'id_review_content'
        }),
        label="Your Written Review *"
    )

    class Meta:
        model = HallReview
        fields = ['rating', 'title', 'content']

