def portal_counts(request):
    try:
        from .models import Notification
        if request.user.is_authenticated:
            return {'unread_notifications': Notification.objects.filter(target=request.user, is_read=False).count()}
    except Exception:
        pass
    return {'unread_notifications': 0}
