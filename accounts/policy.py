from django.core.exceptions import PermissionDenied
from .models import User, SecurityAudit


def rank(user):
    return 4 if user.is_owner else 3 if user.is_superuser else 2 if user.is_staff else 1


def current_actor(request):
    actor = User.objects.get(pk=request.user.pk)
    if not (actor.is_active and actor.is_staff and actor.is_superuser):
        raise PermissionDenied('Active Super Admin required.')
    return actor


def require_lower(actor, target):
    if not actor.is_active or actor.pk == target.pk or rank(actor) <= rank(target):
        raise PermissionDenied('Only strictly lower ranks may be managed.')


def validate_assignment(actor, old, new):
    if old and old.pk == actor.pk:
        if any(getattr(old, f) != getattr(new, f) for f in ('is_active', 'is_staff', 'is_superuser', 'is_owner')):
            raise PermissionDenied('Cannot disable or change your own rank.')
        return
    if old:
        require_lower(actor, old)
    if new.is_owner or rank(new) >= rank(actor):
        raise PermissionDenied('Cannot assign equal or higher rank.')
    if (new.is_superuser or (old and old.is_superuser)) and not actor.is_owner:
        raise PermissionDenied('Only Owner grants/revokes Super Admin.')


def audit(actor, target, action, fields=()):
    SecurityAudit.objects.create(actor_id_value=getattr(actor, 'pk', None), target_id_value=getattr(target, 'pk', None), action=action, fields=','.join(sorted(set(fields))))
