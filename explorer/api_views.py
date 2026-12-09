from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from explorer.models import Laptop
from explorer.serializers import LaptopSerializer


@api_view(["GET"])
@permission_classes([AllowAny])
def explorer_laptops(request):
    serializer = LaptopSerializer(Laptop.objects.all(), many=True)
    return Response(serializer.data, status=status.HTTP_200_OK)
