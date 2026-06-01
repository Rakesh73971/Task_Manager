from rest_framework import viewsets

from .models import Task
from .permissions import IsTaskOwnerOrAdmin, is_admin
from .serializers import TaskSerializer


class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer
    permission_classes = (IsTaskOwnerOrAdmin,)
    filterset_fields = ("status",)
    search_fields = ("title", "description")
    ordering_fields = ("due_date", "created_at", "updated_at", "title")
    ordering = ("due_date", "-created_at")

    def get_queryset(self):
        queryset = Task.objects.select_related("owner")

        if not is_admin(self.request.user):
            return queryset.filter(owner=self.request.user)

        owner_id = self.request.query_params.get("owner")
        if owner_id:
            queryset = queryset.filter(owner_id=owner_id)

        return queryset

    def perform_create(self, serializer):
        if is_admin(self.request.user) and serializer.validated_data.get("owner"):
            serializer.save()
            return

        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        if is_admin(self.request.user):
            serializer.save()
            return

        serializer.save(owner=self.request.user)
