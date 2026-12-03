from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import or_

from app import db
from app.forms import CommentForm, TicketForm
from app.models import CATEGORIES, STATUSES, Comment, Ticket, utc_now

main = Blueprint("main", __name__)


@main.route("/")
def ticket_list():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    category = request.args.get("category", "").strip()

    tickets = Ticket.query
    if search:
        pattern = f"%{search}%"
        tickets = tickets.filter(
            or_(
                Ticket.title.ilike(pattern),
                Ticket.description.ilike(pattern),
                Ticket.requester_name.ilike(pattern),
                Ticket.requester_email.ilike(pattern),
                Ticket.assigned_staff.ilike(pattern),
            )
        )
    if status in STATUSES:
        tickets = tickets.filter_by(status=status)
    if category in CATEGORIES:
        tickets = tickets.filter_by(category=category)

    return render_template(
        "tickets/list.html",
        tickets=tickets.order_by(Ticket.updated_at.desc(), Ticket.id.desc()).all(),
        search=search,
        selected_status=status,
        selected_category=category,
        statuses=STATUSES,
        categories=CATEGORIES,
    )


@main.route("/tickets/new", methods=["GET", "POST"])
def create_ticket():
    form = TicketForm()
    if request.method == "GET":
        form.status.data = "Open"
        form.priority.data = "Normal"
    if form.validate_on_submit():
        ticket = Ticket(
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            requester_name=form.requester_name.data.strip(),
            requester_email=form.requester_email.data.strip(),
            category=form.category.data,
            priority=form.priority.data,
            status=form.status.data,
            assigned_staff=form.assigned_staff.data.strip() or None,
        )
        db.session.add(ticket)
        db.session.commit()
        flash("Your ticket was created successfully.", "success")
        return redirect(url_for("main.ticket_detail", ticket_id=ticket.id))
    return render_template("tickets/form.html", form=form, heading="Create a ticket")


@main.route("/tickets/<int:ticket_id>")
def ticket_detail(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    comment_form = CommentForm()
    return render_template(
        "tickets/detail.html", ticket=ticket, comment_form=comment_form
    )


@main.route("/tickets/<int:ticket_id>/edit", methods=["GET", "POST"])
def edit_ticket(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    form = TicketForm(obj=ticket)
    if form.validate_on_submit():
        form.populate_obj(ticket)
        ticket.title = ticket.title.strip()
        ticket.description = ticket.description.strip()
        ticket.requester_name = ticket.requester_name.strip()
        ticket.requester_email = ticket.requester_email.strip()
        ticket.assigned_staff = ticket.assigned_staff.strip() or None
        db.session.commit()
        flash("Ticket updates were saved.", "success")
        return redirect(url_for("main.ticket_detail", ticket_id=ticket.id))
    return render_template(
        "tickets/form.html", form=form, heading=f"Update ticket #{ticket.id}", ticket=ticket
    )


@main.route("/tickets/<int:ticket_id>/comments", methods=["POST"])
def add_comment(ticket_id):
    ticket = db.get_or_404(Ticket, ticket_id)
    form = CommentForm()
    if form.validate_on_submit():
        ticket.updated_at = utc_now()
        db.session.add(
            Comment(
                ticket=ticket,
                author_name=form.author_name.data.strip(),
                body=form.body.data.strip(),
            )
        )
        db.session.commit()
        flash("Your comment was added.", "success")
    else:
        flash("Please enter your name and a comment before submitting.", "error")
    return redirect(url_for("main.ticket_detail", ticket_id=ticket.id))
