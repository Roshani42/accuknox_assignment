import time
import threading
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import MyModel


# ─────────────────────────────────────────────
# Q1: Proves signals are SYNCHRONOUS
# ─────────────────────────────────────────────
@receiver(post_save, sender=MyModel)
def slow_signal_handler(sender, instance, created, **kwargs):
    """
    This handler sleeps for 2 seconds.
    If signals were async, the caller would NOT wait.
    But because they are SYNCHRONOUS, the caller is blocked
    until this handler finishes.
    """
    if created:
        print(f"  [Signal Q1] Handler STARTED for '{instance.name}'")
        time.sleep(2)   # Simulate heavy work
        print(f"  [Signal Q1] Handler FINISHED after 2 seconds")


# ─────────────────────────────────────────────
# Q2: Proves signals run in the SAME THREAD
# ─────────────────────────────────────────────
@receiver(post_save, sender=MyModel)
def thread_check_handler(sender, instance, created, **kwargs):
    """
    We capture the thread ID inside the signal handler.
    If it matches the caller's thread ID, signals run in the same thread.
    """
    if created:
        signal_thread_id = threading.current_thread().ident
        print(f"  [Signal Q2] Thread inside signal handler : {signal_thread_id}")
