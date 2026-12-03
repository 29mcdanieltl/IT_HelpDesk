from app import db
from app.models import Comment, Ticket


def create_ticket(client, ticket_data):
    return client.post("/tickets/new", data=ticket_data, follow_redirects=True)


def test_create_and_view_ticket(client, ticket_data):
    response = create_ticket(client, ticket_data)

    assert response.status_code == 200
    assert b"Your ticket was created successfully." in response.data
    assert b"Laptop will not start" in response.data
    assert b"Jordan Smith" in response.data


def test_reject_invalid_ticket_input(client, ticket_data):
    ticket_data["requester_email"] = "not-an-email"

    response = client.post("/tickets/new", data=ticket_data)

    assert response.status_code == 200
    assert b"Enter a valid email address." in response.data


def test_reject_whitespace_only_required_fields(client, ticket_data):
    ticket_data["title"] = "   "

    response = client.post("/tickets/new", data=ticket_data)

    assert response.status_code == 200
    assert b"This field is required." in response.data
    with client.application.app_context():
        assert db.session.query(Ticket).count() == 0


def test_search_and_filter_tickets(client, ticket_data):
    create_ticket(client, ticket_data)
    other_ticket = dict(ticket_data)
    other_ticket.update(
        title="Email account question",
        category="Email",
        status="In Progress",
        requester_email="alex@example.edu",
    )
    create_ticket(client, other_ticket)

    response = client.get("/?q=Laptop&status=Open&category=Hardware")

    assert b"Laptop will not start" in response.data
    assert b"Email account question" not in response.data


def test_update_ticket_and_assign_staff(client, ticket_data):
    create_ticket(client, ticket_data)
    with client.application.app_context():
        ticket_id = db.session.query(Ticket).one().id

    ticket_data.update(
        status="In Progress",
        assigned_staff="Alex Chen",
        priority="Urgent",
    )
    response = client.post(f"/tickets/{ticket_id}/edit", data=ticket_data, follow_redirects=True)

    assert response.status_code == 200
    assert b"Ticket updates were saved." in response.data
    assert b"In Progress" in response.data
    assert b"Alex Chen" in response.data
    assert b"Urgent" in response.data


def test_add_comment_to_ticket(client, ticket_data):
    create_ticket(client, ticket_data)
    with client.application.app_context():
        ticket = db.session.query(Ticket).one()
        ticket_id = ticket.id
        previous_updated_at = ticket.updated_at

    response = client.post(
        f"/tickets/{ticket_id}/comments",
        data={"author_name": "Alex Chen", "body": "I will check the laptop today."},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Your comment was added." in response.data
    assert b"I will check the laptop today." in response.data
    with client.application.app_context():
        assert db.session.query(Comment).count() == 1
        assert db.session.get(Ticket, ticket_id).updated_at >= previous_updated_at


def test_filters_do_not_accept_unknown_values(client, ticket_data):
    create_ticket(client, ticket_data)

    response = client.get("/?status=unknown&category=unknown")

    assert b"Laptop will not start" in response.data
