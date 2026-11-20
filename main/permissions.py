from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrProfileOwnerOrReadOnly(BasePermission):
    message = "Anda tidak memiliki izin untuk mengubah profil ini."

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if not request.user.is_authenticated:
            return False
        return request.user.is_superuser or obj.user == request.user

class CannotReportSelf(BasePermission):
    message = "Anda tidak dapat melaporkan diri sendiri."

    def has_object_permission(self, request, view, obj):
        return request.user.is_authenticated and obj.user != request.user


class IsSuperUser(BasePermission):
    message = "Hanya admin (superuser) yang dapat melihat daftar laporan."

    def has_permission(self, request, view):
        return request.user.is_superuser