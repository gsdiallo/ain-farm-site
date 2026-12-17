from django.core.management.base import BaseCommand

from guide.knowledge import seed_entries


class Command(BaseCommand):
    help = "Installe les connaissances par défaut du guide AIN Farm sans écraser les retouches existantes."

    def handle(self, *args, **options):
        created = seed_entries()
        self.stdout.write(self.style.SUCCESS(
            f"Guide AIN Farm : {created} connaissance(s) ajoutée(s)."
        ))
