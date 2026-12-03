from django.urls import path

from . import views

urlpatterns = [
    path("", views.ticket_list, name="ticket-list"),
    path("tickets/new/", views.ticket_create, name="ticket-create"),
    path("tickets/<int:ticket_id>/", views.ticket_detail, name="ticket-detail"),
    path("tickets/<int:ticket_id>/comment/", views.comment_create, name="comment-create"),
    path("tickets/<int:ticket_id>/status/", views.ticket_status_update, name="ticket-status"),
    path(
        "tickets/<int:ticket_id>/assign/",
        views.ticket_assign,
        name="ticket-assign",
    ),
    path("users/", views.user_list, name="user-list"),
    path("users/new/", views.user_create, name="user-create"),
    path("users/<int:user_id>/role/", views.user_role_update, name="user-role"),
    path("users/<int:user_id>/deactivate/", views.user_deactivate, name="user-deactivate"),
]
