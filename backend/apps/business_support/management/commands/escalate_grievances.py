from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import notify_superadmins

from ...models import SupportTicket


class Command(BaseCommand):
    help = "Escalate open grievance tickets whose SLA deadline has passed."

    def handle(self, *args, **options):
        now = timezone.now()
        tickets = SupportTicket.objects.filter(
            status__in=[SupportTicket.Status.OPEN, SupportTicket.Status.IN_PROGRESS],
            sla_due_at__lte=now,
            escalated_at__isnull=True,
        )
        escalated = 0
        for ticket in tickets:
            ticket.escalated_at = now
            ticket.escalation_level = ticket.escalation_level + 1
            ticket.save(update_fields=["escalated_at", "escalation_level", "updated_at"])
            notify_superadmins(
                notification_type=Notification.NotificationType.SYSTEM_ALERT,
                title="Grievance SLA breached",
                message=f"Support ticket #{ticket.id} breached its {ticket.priority.lower()} priority SLA.",
                target=ticket,
                target_url="/superadmin/support",
                metadata={
                    "ticket_id": ticket.id,
                    "escalation_level": ticket.escalation_level,
                    "sla_due_at": ticket.sla_due_at.isoformat() if ticket.sla_due_at else None,
                },
            )
            escalated += 1

        self.stdout.write(
            self.style.SUCCESS(f"Escalated {escalated} grievance ticket(s).")
        )
