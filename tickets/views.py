from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    CommentForm,
    TicketAssignmentForm,
    TicketCreateForm,
    TicketStatusForm,
    UserCreateForm,
    UserRoleForm,
)
from .models import Comment, Ticket, User


def role_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.role not in roles:
                return HttpResponseForbidden("You do not have permission to perform this action.")
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator


def visible_ticket_or_404(user, ticket_id):
    queryset = Ticket.objects.select_related("requester", "assigned_agent")
    if user.role == User.Role.REQUESTER:
        queryset = queryset.filter(requester=user)
    elif user.role == User.Role.AGENT:
        queryset = queryset.filter(assigned_agent=user)
    elif user.role != User.Role.ADMIN:
        raise Http404
    return get_object_or_404(queryset, pk=ticket_id)


@login_required
def ticket_list(request):
    if request.user.role == User.Role.REQUESTER:
        tickets = Ticket.objects.filter(requester=request.user)
    elif request.user.role == User.Role.AGENT:
        tickets = Ticket.objects.filter(assigned_agent=request.user)
    elif request.user.role == User.Role.ADMIN:
        tickets = Ticket.objects.all()
    else:
        return HttpResponseForbidden("You do not have permission to view tickets.")
    return render(request, "tickets/ticket_list.html", {"tickets": tickets})


@role_required(User.Role.REQUESTER)
def ticket_create(request):
    if request.method == "POST":
        form = TicketCreateForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.requester = request.user
            ticket.save()
            messages.success(request, "Ticket submitted.")
            return redirect("ticket-detail", ticket_id=ticket.pk)
    else:
        form = TicketCreateForm()
    return render(request, "tickets/ticket_form.html", {"form": form})


@login_required
def ticket_detail(request, ticket_id):
    ticket = visible_ticket_or_404(request.user, ticket_id)
    comment_form = CommentForm() if request.user.role in {User.Role.REQUESTER, User.Role.AGENT} else None
    status_transitions = {
        Ticket.Status.OPEN: [
            Ticket.Status.IN_PROGRESS,
            Ticket.Status.RESOLVED,
        ],
        Ticket.Status.IN_PROGRESS: [Ticket.Status.RESOLVED],
        Ticket.Status.REOPENED: [
            Ticket.Status.IN_PROGRESS,
            Ticket.Status.RESOLVED,
        ],
        Ticket.Status.RESOLVED: [],
    }
    status_form = None
    if request.user.role == User.Role.AGENT and ticket.assigned_agent_id == request.user.id:
        choices = [
            (status, Ticket.Status(status).label)
            for status in status_transitions[ticket.status]
        ]
        if choices:
            status_form = TicketStatusForm(
                statuses=choices, initial={"status": choices[0][0]}
            )
    assignment_form = TicketAssignmentForm(initial={"assigned_agent": ticket.assigned_agent}) if (
        request.user.role == User.Role.ADMIN
    ) else None
    return render(
        request,
        "tickets/ticket_detail.html",
        {
            "ticket": ticket,
            "comments": ticket.comments.select_related("author"),
            "comment_form": comment_form,
            "status_form": status_form,
            "assignment_form": assignment_form,
            "can_reopen": request.user.role == User.Role.REQUESTER
            and ticket.status == Ticket.Status.RESOLVED,
        },
    )


@require_POST
@login_required
def comment_create(request, ticket_id):
    ticket = visible_ticket_or_404(request.user, ticket_id)
    if request.user.role not in {User.Role.REQUESTER, User.Role.AGENT}:
        return HttpResponseForbidden("You do not have permission to comment.")
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.ticket = ticket
        comment.author = request.user
        comment.save()
        Ticket.objects.filter(pk=ticket.pk).update(updated_at=timezone.now())
        messages.success(request, "Comment added.")
    else:
        messages.error(request, "Enter a comment before submitting.")
    return redirect("ticket-detail", ticket_id=ticket.pk)


@require_POST
@login_required
def ticket_status_update(request, ticket_id):
    ticket = visible_ticket_or_404(request.user, ticket_id)
    if request.user.role == User.Role.REQUESTER:
        if ticket.status != Ticket.Status.RESOLVED or request.POST.get("status") != Ticket.Status.REOPENED:
            return HttpResponseForbidden("Requesters may only reopen resolved tickets.")
        new_status = Ticket.Status.REOPENED
    elif (
        request.user.role == User.Role.AGENT
        and ticket.assigned_agent_id == request.user.id
    ):
        form = TicketStatusForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Choose a valid ticket status.")
            return redirect("ticket-detail", ticket_id=ticket.pk)
        new_status = form.cleaned_data["status"]
        allowed = {
            Ticket.Status.OPEN: {Ticket.Status.IN_PROGRESS, Ticket.Status.RESOLVED},
            Ticket.Status.IN_PROGRESS: {Ticket.Status.RESOLVED},
            Ticket.Status.REOPENED: {Ticket.Status.IN_PROGRESS, Ticket.Status.RESOLVED},
            Ticket.Status.RESOLVED: set(),
        }
        if new_status not in allowed[ticket.status]:
            return HttpResponseForbidden("That status transition is not allowed.")
    else:
        return HttpResponseForbidden("You do not have permission to change this ticket.")

    ticket.status = new_status
    ticket.resolved_at = timezone.now() if new_status == Ticket.Status.RESOLVED else None
    ticket.save(update_fields=["status", "resolved_at", "updated_at"])
    messages.success(request, "Ticket status updated.")
    return redirect("ticket-detail", ticket_id=ticket.pk)


@require_POST
@role_required(User.Role.ADMIN)
def ticket_assign(request, ticket_id):
    ticket = get_object_or_404(Ticket, pk=ticket_id)
    form = TicketAssignmentForm(request.POST)
    if form.is_valid():
        ticket.assigned_agent = form.cleaned_data["assigned_agent"]
        ticket.save(update_fields=["assigned_agent", "updated_at"])
        messages.success(request, "Ticket assignment updated.")
    else:
        messages.error(request, "Choose an active agent or unassign the ticket.")
    return redirect("ticket-detail", ticket_id=ticket.pk)


@role_required(User.Role.ADMIN)
def user_list(request):
    users = User.objects.order_by("username")
    return render(
        request,
        "tickets/user_list.html",
        {"users": users, "role_choices": User.Role.choices},
    )


@role_required(User.Role.ADMIN)
def user_create(request):
    if request.method == "POST":
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"User {user.username} created.")
            return redirect("user-list")
    else:
        form = UserCreateForm()
    return render(request, "tickets/user_form.html", {"form": form, "title": "Create user"})


@role_required(User.Role.ADMIN)
@require_POST
def user_role_update(request, user_id):
    user = get_object_or_404(User, pk=user_id)
    if user.is_superuser:
        return HttpResponseForbidden("Superuser roles cannot be changed here.")
    if user.pk == request.user.pk:
        return HttpResponseForbidden("You cannot change your own role.")
    form = UserRoleForm(request.POST, instance=user)
    if not form.is_valid():
        messages.error(request, "Choose a valid role.")
        return redirect("user-list")
    new_role = form.cleaned_data["role"]
    if user.role == User.Role.ADMIN and new_role != User.Role.ADMIN:
        remaining_admins = User.objects.filter(
            role=User.Role.ADMIN, is_active=True
        ).exclude(pk=user.pk).count()
        if user.is_active and not remaining_admins:
            return HttpResponseForbidden("The last active admin cannot be demoted.")
    form.save()
    messages.success(request, f"Role updated for {user.username}.")
    return redirect("user-list")


@role_required(User.Role.ADMIN)
@require_POST
@transaction.atomic
def user_deactivate(request, user_id):
    user = get_object_or_404(User.objects.select_for_update(), pk=user_id)
    if user.is_superuser:
        return HttpResponseForbidden("Superusers cannot be deactivated here.")
    if user.pk == request.user.pk:
        return HttpResponseForbidden("You cannot deactivate your own account.")
    if user.is_active and user.role == User.Role.ADMIN:
        remaining_admins = User.objects.filter(
            role=User.Role.ADMIN, is_active=True
        ).exclude(pk=user.pk).count()
        if not remaining_admins:
            return HttpResponseForbidden("The last active admin cannot be deactivated.")
    user.is_active = False
    user.save(update_fields=["is_active"])
    messages.success(request, f"User {user.username} deactivated. Ticket history is retained.")
    return redirect("user-list")
