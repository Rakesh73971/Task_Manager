from rest_framework import permissions


def is_admin(user):
    return (
        user
        and user.is_authenticated
        and (user.is_staff or user.groups.filter(name="Admin").exists())
    )


class IsTaskOwnerOrAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return is_admin(request.user) or obj.owner == request.user


class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_admin(request.user)
