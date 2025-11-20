from django.db import models
from django.conf import settings

class AdminMessage(models.Model):
    """
    Simple message model for admin <-> owner chat.
    sender    : FK to User (admin or owner)
    recipient : FK to User (owner or admin)
    text      : message body
    created_at: timestamp
    seen      : whether recipient has seen the message
    emailed   : whether an email alert was sent to recipient
    """
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='admin_sent_messages'
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='admin_received_messages'
    )
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    seen = models.BooleanField(default=False)
    emailed = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Msg {self.id} {self.sender} → {self.recipient} @ {self.created_at}"