from getpass import getpass

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from research.community import ROLES


class Command(BaseCommand):
    help = 'Create one local demo account, without exposing its password.'

    def add_arguments(self, parser):
        parser.add_argument('username', choices=ROLES)

    def handle(self, *args, **options):
        model = get_user_model()
        name = options['username']
        if model.objects.filter(username=name).exists():
            raise CommandError('Account exists; no changes made.')
        user = model(username=name)
        password = getpass('Password: ')
        if password != getpass('Repeat password: '):
            raise CommandError('Passwords differ.')
        try:
            validate_password(password, user)
        except ValidationError as exc:
            raise CommandError('; '.join(exc.messages)) from exc
        user.set_password(password)
        user.save()
        self.stdout.write(self.style.SUCCESS('Demo account created.'))
