from django.shortcuts import get_object_or_404
from explorer.models import Laptop
from main.serializers import LaptopSerializer
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from main.models import Profile, Report
from main.permissions import CannotReportSelf, IsAdminOrProfileOwnerOrReadOnly, IsSuperUser
from main.serializers import ProfileSerializer, ReportSerializer


class CustomAuthToken(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        token, created = Token.objects.get_or_create(user=user)
        profile, created_profile = Profile.objects.get_or_create(user=user)
        return Response(
            {
                "token": token.key,
                "profile_id": str(profile.id),
            },
            status=status.HTTP_200_OK,
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def profile_list(request):
    username_query = request.GET.get("username", "").strip()
    profiles = Profile.objects.select_related("user").all()

    if username_query:
        profiles = profiles.filter(user__username__icontains=username_query)

    serializer = ProfileSerializer(profiles, many=True, context={"request": request})
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET", "PUT", "PATCH"])
@permission_classes([IsAdminOrProfileOwnerOrReadOnly])
def profile_detail(request, profile_id):
    profile = get_object_or_404(Profile.objects.select_related("user"), pk=profile_id)
    for permission in [IsAdminOrProfileOwnerOrReadOnly()]:
        if not permission.has_object_permission(request, None, profile):
            return Response({"detail": permission.message}, status=status.HTTP_403_FORBIDDEN)

    if request.method == "GET":
        serializer = ProfileSerializer(profile, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    partial = request.method == "PATCH"
    serializer = ProfileSerializer(
        profile,
        data=request.data,
        partial=partial,
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([IsSuperUser])
def report_list(request):
    reports = Report.objects.select_related("reporter", "reported_user").all()
    serializer = ReportSerializer(reports, many=True, context={"request": request})
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(["POST"])
@permission_classes([IsAuthenticated, CannotReportSelf])
def profile_report(request, profile_id):
    profile = get_object_or_404(Profile.objects.select_related("user"), pk=profile_id)

    permission = CannotReportSelf()
    if not permission.has_object_permission(request, None, profile):
        return Response({"detail": permission.message}, status=status.HTTP_403_FORBIDDEN)

    serializer = ReportSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    serializer.save(reporter=request.user, reported_user=profile.user)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def api_logout(request):
    if request.auth is not None:
        request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([AllowAny])
def explorer_laptops(request):
    serializer = LaptopSerializer(Laptop.objects.all(), many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)
