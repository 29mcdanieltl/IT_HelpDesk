import re

from flask_wtf import FlaskForm
from wtforms import SelectChoice, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, InputRequired, Length, ValidationError

from app.models import CATEGORIES, PRIORITIES, STATUSES


def trim(value):
    return value.strip() if isinstance(value, str) else value


def valid_email(form, field):
    email = field.data or ""
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValidationError("Enter a valid email address.")


class TicketForm(FlaskForm):
    title = StringField(
        "Title", filters=[trim], validators=[DataRequired(), Length(max=120)]
    )
    description = TextAreaField(
        "Description", filters=[trim], validators=[DataRequired(), Length(max=5000)]
    )
    requester_name = StringField(
        "Requester name", filters=[trim], validators=[DataRequired(), Length(max=100)]
    )
    requester_email = StringField(
        "Requester email",
        filters=[trim],
        validators=[DataRequired(), Length(max=254), valid_email],
    )
    category = SelectField(
        "Category",
        choices=[SelectChoice(value, value) for value in CATEGORIES],
        validators=[InputRequired()],
    )
    priority = SelectField(
        "Priority",
        choices=[SelectChoice(value, value) for value in PRIORITIES],
        validators=[InputRequired()],
    )
    status = SelectField(
        "Status",
        choices=[SelectChoice(value, value) for value in STATUSES],
        validators=[InputRequired()],
    )
    assigned_staff = StringField(
        "Assigned IT staff",
        filters=[trim],
        validators=[Length(max=100)],
        description="Leave blank if nobody is assigned yet.",
    )
    submit = SubmitField("Save ticket")


class CommentForm(FlaskForm):
    author_name = StringField(
        "Your name", filters=[trim], validators=[DataRequired(), Length(max=100)]
    )
    body = TextAreaField(
        "Note or comment",
        filters=[trim],
        validators=[DataRequired(), Length(max=3000)],
    )
    submit = SubmitField("Add comment")
