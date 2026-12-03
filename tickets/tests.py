from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Comment, Ticket

User = get_user_model()


class HelpdeskWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.requester = User.objects.create_user(
            username="requester", password="StrongPass123!", role=User.Role.REQUESTER
        )
        cls.other_requester = User.objects.create_user(
            username="other", password="StrongPass123!", role=User.Role.REQUESTER
        )
        cls.agent = User.objects.create_user(
            username="agent", password="StrongPass123!", role=User.Role.AGENT
        )
        cls.other_agent = User.objects.create_user(
            username="other-agent", password="StrongPass123!", role=User.Role.AGENT
        )
        cls.admin = User.objects.create_user(
            username="admin", password="StrongPass123!", role=User.Role.ADMIN
        )
        cls.ticket = Ticket.objects.create(
            requester=cls.requester,
            assigned_agent=cls.agent,
            subject="Laptop issue",
            description="Laptop will not start.",
        )
        cls.other_ticket = Ticket.objects.create(
            requester=cls.other_requester,
            subject="Printer issue",
            description="Printer is offline.",
        )

    def test_login_required_and_authentication(self):
        response = self.client.get(reverse("ticket-list"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('ticket-list')}")
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertTrue(
            self.client.login(username="requester", password="StrongPass123!")
        )
        self.assertEqual(self.client.get(reverse("ticket-list")).status_code, 200)

    def test_createsuperuser_gets_application_admin_role(self):
        superuser = User.objects.create_superuser(
            username="root", email="root@example.com", password="StrongPass123!"
        )
        self.assertEqual(superuser.role, User.Role.ADMIN)
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_superuser)

    def test_requester_sees_only_own_tickets_and_cannot_open_another(self):
        self.client.force_login(self.requester)
        response = self.client.get(reverse("ticket-list"))
        self.assertContains(response, "Laptop issue")
        self.assertNotContains(response, "Printer issue")
        self.assertEqual(
            self.client.get(
                reverse("ticket-detail", args=[self.other_ticket.pk])
            ).status_code,
            404,
        )

    def test_agent_sees_and_opens_only_assigned_tickets(self):
        self.client.force_login(self.agent)
        response = self.client.get(reverse("ticket-list"))
        self.assertContains(response, "Laptop issue")
        self.assertNotContains(response, "Printer issue")
        self.assertEqual(
            self.client.get(
                reverse("ticket-detail", args=[self.other_ticket.pk])
            ).status_code,
            404,
        )

    def test_role_permissions_block_agent_assignment_and_user_admin(self):
        self.client.force_login(self.agent)
        response = self.client.post(
            reverse("ticket-assign", args=[self.ticket.pk]),
            {"assigned_agent": self.other_agent.pk},
        )
        self.assertEqual(response.status_code, 403)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.assigned_agent, self.agent)
        self.assertEqual(self.client.get(reverse("user-list")).status_code, 403)

    def test_admin_can_assign_only_active_agents(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(
                reverse("ticket-detail", args=[self.ticket.pk])
            ).status_code,
            200,
        )
        response = self.client.post(
            reverse("ticket-assign", args=[self.ticket.pk]),
            {"assigned_agent": self.other_agent.pk},
        )
        self.assertRedirects(
            response, reverse("ticket-detail", args=[self.ticket.pk])
        )
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.assigned_agent, self.other_agent)

        self.other_agent.is_active = False
        self.other_agent.save(update_fields=["is_active"])
        unassigned = Ticket.objects.create(
            requester=self.requester,
            subject="Unassigned ticket",
            description="No agent assigned.",
        )
        response = self.client.post(
            reverse("ticket-assign", args=[unassigned.pk]),
            {"assigned_agent": self.other_agent.pk},
        )
        self.assertEqual(response.status_code, 302)
        unassigned.refresh_from_db()
        self.assertIsNone(unassigned.assigned_agent)

    def test_requester_cannot_assign_or_change_role_with_forged_fields(self):
        self.client.force_login(self.requester)
        response = self.client.post(
            reverse("ticket-create"),
            {
                "subject": "New request",
                "description": "Need support.",
                "status": Ticket.Status.RESOLVED,
                "requester": self.other_requester.pk,
                "assigned_agent": self.agent.pk,
            },
        )
        self.assertEqual(response.status_code, 302)
        created = Ticket.objects.get(subject="New request")
        self.assertEqual(created.requester, self.requester)
        self.assertIsNone(created.assigned_agent)
        self.assertEqual(created.status, Ticket.Status.OPEN)
        self.assertEqual(
            self.client.post(
                reverse("user-role", args=[self.requester.pk]),
                {"role": User.Role.ADMIN},
            ).status_code,
            403,
        )
        self.requester.refresh_from_db()
        self.assertEqual(self.requester.role, User.Role.REQUESTER)

    def test_requester_and_assigned_agent_can_add_visible_comments(self):
        self.client.force_login(self.requester)
        response = self.client.post(
            reverse("comment-create", args=[self.ticket.pk]), {"body": "I can meet now."}
        )
        self.assertRedirects(response, reverse("ticket-detail", args=[self.ticket.pk]))
        comment = Comment.objects.get(ticket=self.ticket)
        self.assertEqual(comment.author, self.requester)
        self.assertContains(
            self.client.get(reverse("ticket-detail", args=[self.ticket.pk])),
            "I can meet now.",
        )

        self.client.force_login(self.agent)
        self.client.post(
            reverse("comment-create", args=[self.ticket.pk]), {"body": "I will investigate."}
        )
        self.assertEqual(Comment.objects.filter(ticket=self.ticket).count(), 2)

    def test_admin_cannot_add_comment_and_unassigned_agent_cannot_comment(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.post(
                reverse("comment-create", args=[self.ticket.pk]), {"body": "Admin note"}
            ).status_code,
            403,
        )
        self.client.force_login(self.other_agent)
        self.assertEqual(
            self.client.post(
                reverse("comment-create", args=[self.ticket.pk]), {"body": "Unauthorized"}
            ).status_code,
            404,
        )
        self.assertFalse(Comment.objects.exists())

    def test_agent_status_lifecycle_and_requester_reopen(self):
        self.client.force_login(self.agent)
        self.assertEqual(
            self.client.post(
                reverse("ticket-status", args=[self.ticket.pk]),
                {"status": Ticket.Status.IN_PROGRESS},
            ).status_code,
            302,
        )
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.IN_PROGRESS)

        self.client.post(
            reverse("ticket-status", args=[self.ticket.pk]),
            {"status": Ticket.Status.RESOLVED},
        )
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.RESOLVED)
        self.assertIsNotNone(self.ticket.resolved_at)

        self.client.force_login(self.requester)
        self.client.post(
            reverse("ticket-status", args=[self.ticket.pk]),
            {"status": Ticket.Status.REOPENED},
        )
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.REOPENED)
        self.assertIsNone(self.ticket.resolved_at)

    def test_invalid_status_transitions_are_rejected(self):
        self.client.force_login(self.agent)
        response = self.client.post(
            reverse("ticket-status", args=[self.ticket.pk]),
            {"status": Ticket.Status.REOPENED},
        )
        self.assertEqual(response.status_code, 403)
        self.ticket.refresh_from_db()
        self.assertEqual(self.ticket.status, Ticket.Status.OPEN)

        self.client.force_login(self.other_agent)
        self.assertEqual(
            self.client.post(
                reverse("ticket-status", args=[self.ticket.pk]),
                {"status": Ticket.Status.RESOLVED},
            ).status_code,
            404,
        )

    def test_deactivation_preserves_ticket_and_comment_history(self):
        comment = Comment.objects.create(
            ticket=self.ticket, author=self.requester, body="History should remain."
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("user-deactivate", args=[self.requester.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.requester.refresh_from_db()
        self.assertFalse(self.requester.is_active)
        self.assertTrue(Ticket.objects.filter(pk=self.ticket.pk).exists())
        self.assertTrue(Comment.objects.filter(pk=comment.pk).exists())

    def test_user_creation_and_role_updates_are_admin_only(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("user-list")).status_code, 200)
        response = self.client.post(
            reverse("user-create"),
            {
                "username": "new-agent",
                "email": "new-agent@example.com",
                "first_name": "New",
                "last_name": "Agent",
                "role": User.Role.AGENT,
                "password1": "StrongPass123!A",
                "password2": "StrongPass123!A",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.get(username="new-agent").role, User.Role.AGENT)

        self.client.post(
            reverse("user-role", args=[self.other_requester.pk]),
            {"role": User.Role.AGENT},
        )
        self.other_requester.refresh_from_db()
        self.assertEqual(self.other_requester.role, User.Role.AGENT)

    def test_last_admin_cannot_be_demoted_or_deactivated(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.post(
                reverse("user-role", args=[self.admin.pk]),
                {"role": User.Role.REQUESTER},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(reverse("user-deactivate", args=[self.admin.pk])).status_code,
            403,
        )
