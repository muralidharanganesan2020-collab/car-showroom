"""Forms for inquiries and test-drive bookings."""
from django import forms
from django.utils import timezone

from .models import Inquiry

INPUT_CLASSES = (
    "w-full rounded-xl border border-white/10 bg-white/[0.04] px-4 py-3 text-sm "
    "text-slate-100 placeholder-slate-500 outline-none transition "
    "focus:border-accent focus:bg-white/[0.06] focus:ring-2 focus:ring-accent/25"
)
SELECT_CLASSES = (
    "w-full appearance-none rounded-xl border border-white/10 bg-panel-2 px-4 py-3 "
    "text-sm text-slate-100 outline-none transition focus:border-accent "
    "focus:ring-2 focus:ring-accent/25"
)
TEXTAREA_CLASSES = INPUT_CLASSES + " resize-y min-h-[128px]"


class InquiryForm(forms.ModelForm):
    """Saves general inquiries, test-drive bookings and contact messages."""

    class Meta:
        model = Inquiry
        fields = [
            "name",
            "email",
            "phone",
            "inquiry_type",
            "preferred_date",
            "message",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": INPUT_CLASSES,
                    "placeholder": "Alex Morgan",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": INPUT_CLASSES,
                    "placeholder": "alex@example.com",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": INPUT_CLASSES,
                    "placeholder": "+1 (512) 555-0123",
                    "autocomplete": "tel",
                    "inputmode": "tel",
                }
            ),
            "inquiry_type": forms.Select(
                attrs={"class": SELECT_CLASSES, "data-inquiry-type": "true"}
            ),
            "preferred_date": forms.DateInput(
                attrs={"class": INPUT_CLASSES, "type": "date"},
                format="%Y-%m-%d",
            ),
            "message": forms.Textarea(
                attrs={
                    "class": TEXTAREA_CLASSES,
                    "placeholder": "Tell us what you're looking for, or when you'd like to visit…",
                    "rows": 4,
                }
            ),
        }
        labels = {
            "name": "Full name",
            "email": "Email address",
            "phone": "Phone number",
            "inquiry_type": "How can we help?",
            "preferred_date": "Preferred date",
            "message": "Message",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["preferred_date"].widget.attrs["min"] = (
            timezone.localdate().isoformat()
        )
        self.fields["message"].required = False

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 2:
            raise forms.ValidationError("Please enter your full name.")
        return name

    def clean_preferred_date(self):
        preferred_date = self.cleaned_data.get("preferred_date")
        if preferred_date and preferred_date < timezone.localdate():
            raise forms.ValidationError("Please choose today or a future date.")
        return preferred_date

    def clean(self):
        cleaned_data = super().clean()
        inquiry_type = cleaned_data.get("inquiry_type")
        preferred_date = cleaned_data.get("preferred_date")

        if inquiry_type == Inquiry.InquiryType.TEST_DRIVE and not preferred_date:
            self.add_error(
                "preferred_date",
                "Please choose a preferred date for your test drive.",
            )

        # A general inquiry never carries a test-drive date.
        if inquiry_type != Inquiry.InquiryType.TEST_DRIVE:
            cleaned_data["preferred_date"] = None

        return cleaned_data
