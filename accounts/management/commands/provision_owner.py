from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from accounts.models import User
from accounts.policy import audit


class Command(BaseCommand):
    help = 'Trusted local initial Owner selection, transfer or recovery by exact username.'

    def add_arguments(self, parser):
        parser.add_argument('username')
        parser.add_argument('--mode', choices=['initial', 'transfer', 'recovery'], required=True)
        parser.add_argument('--from-owner')
        parser.add_argument('--confirm', required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        if options['confirm'] != options['username']:
            raise CommandError('Confirmation must match destination username.')
        User.objects.filter(is_owner=True).update(is_owner=True)
        owner = User.objects.select_for_update().filter(is_owner=True).first()
        try:
            target = User.objects.select_for_update().get(username=options['username'])
        except User.DoesNotExist:
            raise CommandError('Destination account must already exist.')
        if not target.is_active or not target.has_usable_password():
            raise CommandError('Destination must be active with a usable password.')
        if options['mode'] == 'initial':
            if owner or options['from_owner']:
                raise CommandError('Initial selection requires no Owner and no --from-owner.')
        elif not owner or options['from_owner'] != owner.username or owner.pk == target.pk:
            raise CommandError('Transfer/recovery requires exact current --from-owner and different destination.')
        if owner:
            owner.is_owner = False
            owner.save(update_fields=['is_owner'])
            audit(None, owner, 'owner.release')
        target.is_owner = target.is_staff = target.is_superuser = target.is_active = True
        target.save(update_fields=['is_owner', 'is_staff', 'is_superuser', 'is_active'])
        audit(None, target, 'owner.' + options['mode'])
        self.stdout.write(self.style.SUCCESS('Owner selected; previous Owner remains Super Admin.'))
