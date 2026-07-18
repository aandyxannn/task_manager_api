from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Доступ до задачі має лише її власник — і на читання, і на запис."""

    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id
