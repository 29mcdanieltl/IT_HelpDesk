from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Comment, Ticket, User


class TicketCreateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["subject", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3})}


class TicketStatusForm(forms.Form):
    status = forms.ChoiceField(choices=())

    def __init__(self, *args, statuses=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["status"].choices = statuses or Ticket.Status.choices


class TicketAssignmentForm(forms.Form):
    assigned_agent = forms.ModelChoiceField(
        queryset=User.objects.none(), required=False, empty_label="Unassigned"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigned_agent"].queryset = User.objects.filter(
            role=User.Role.AGENT, is_active=True
        ).order_by("username")


class UserCreateForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "first_name", "last_name", "role")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email


class UserRoleForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["role"]
