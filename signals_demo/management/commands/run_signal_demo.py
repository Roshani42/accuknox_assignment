"""
Management command that demonstrates all three signal questions.
Run with:  python manage.py run_signal_demo
"""
import time
import threading
from django.core.management.base import BaseCommand
from django.db import transaction
from signals_demo.models import MyModel


class Command(BaseCommand):
    help = "Demonstrates Django signal behaviour (Q1, Q2, Q3)"

    def handle(self, *args, **options):
        self.stdout.write("\n" + "=" * 60)

        # ── Q1: Synchronous proof ──────────────────────────────────
        self.stdout.write("\n[Q1] Proving signals are SYNCHRONOUS")
        self.stdout.write("  Caller: about to call MyModel.objects.create() ...")
        start = time.time()
        MyModel.objects.create(name="SyncTest")
        elapsed = time.time() - start
        self.stdout.write(
            f"  Caller: create() returned after {elapsed:.2f}s  "
            f"(≥2 s proves caller WAITED → signals are synchronous)\n"
        )

        # ── Q2: Same-thread proof ──────────────────────────────────
        self.stdout.write("[Q2] Proving signals run in the SAME THREAD as caller")
        caller_thread_id = threading.current_thread().ident
        self.stdout.write(f"  Caller thread ID                    : {caller_thread_id}")
        # The signal handler prints its thread ID; compare visually
        MyModel.objects.create(name="ThreadTest")
        self.stdout.write(
            "  ↑ If both IDs match → signal runs in the SAME thread.\n"
        )

        # ── Q3: Same DB transaction proof ─────────────────────────
        self.stdout.write("[Q3] Proving signals run in the SAME DB transaction")
        self.stdout.write("  Strategy: raise an exception INSIDE the signal handler")
        self.stdout.write("  and show that the original save() is ALSO rolled back.\n")

        count_before = MyModel.objects.count()
        self.stdout.write(f"  Row count BEFORE attempted save : {count_before}")

        try:
            # transaction.atomic() so the rollback is visible even in the
            # management command (which itself runs outside a transaction).
            with transaction.atomic():
                # Temporarily connect a handler that raises an exception
                from django.db.models.signals import post_save
                from django.dispatch import receiver

                def rollback_handler(sender, instance, created, **kwargs):
                    if instance.name == "TransactionTest":
                        raise Exception("Intentional error inside signal handler")

                post_save.connect(rollback_handler, sender=MyModel)
                try:
                    MyModel.objects.create(name="TransactionTest")
                except Exception as e:
                    self.stdout.write(f"  Exception caught: {e}")
                    raise   # re-raise so the atomic block rolls back
                finally:
                    post_save.disconnect(rollback_handler, sender=MyModel)

        except Exception:
            pass  # already printed the message above

        count_after = MyModel.objects.count()
        self.stdout.write(f"  Row count AFTER  attempted save : {count_after}")
        if count_after == count_before:
            self.stdout.write(
                "  ✓ Count unchanged → the save was ROLLED BACK together with the "
                "signal → they share the SAME transaction.\n"
            )
        else:
            self.stdout.write("  ✗ Unexpected: row was committed despite the error.\n")

        self.stdout.write("=" * 60 + "\n")
