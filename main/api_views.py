from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from main.models import Profile, Report
from main.permissions import CannotReportSelf, IsAdminOrProfileOwnerOrReadOnly, IsSuperUser
from main.serializers import ProfileSerializer, ReportSerializer


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([AllowAny])
def profile_list(request):
    username_query = request.GET.get("username", "").strip()
    profiles = Profile.objects.select_related("user").all()

    if username_query:
        profiles = profiles.filter(user__username__icontains=username_query)

    serializer = ProfileSerializer(profiles, many=True, context={"request": request})
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["GET", "PUT", "PATCH"])
@authentication_classes([SessionAuthentication])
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
@authentication_classes([SessionAuthentication])
@permission_classes([IsSuperUser])
def report_list(request):
    reports = Report.objects.select_related("reporter", "reported_user").all()
    serializer = ReportSerializer(reports, many=True, context={"request": request})
    return Response(serializer.data, status=status.HTTP_200_OK)

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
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

