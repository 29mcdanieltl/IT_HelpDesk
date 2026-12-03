from datetime import datetime, timezone

from app import db

STATUSES = ("Open", "In Progress", "Resolved", "Closed")
CATEGORIES = ("Hardware", "Software", "Network", "Access", "Email", "Other")
PRIORITIES = ("Low", "Normal", "High", "Urgent")


def utc_now():
    return datetime.now(timezone.utc)


class Ticket(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    requester_name = db.Column(db.String(100), nullable=False)
    requester_email = db.Column(db.String(254), nullable=False)
    category = db.Column(db.String(30), nullable=False)
    priority = db.Column(db.String(20), nullable=False, default="Normal")
    status = db.Column(db.String(20), nullable=False, default="Open")
    assigned_staff = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )
    comments = db.relationship(
        "Comment",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ticket_id = db.Column(
        db.Integer, db.ForeignKey("ticket.id"), nullable=False, index=True
    )
    author_name = db.Column(db.String(100), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    ticket = db.relationship("Ticket", back_populates="comments")
