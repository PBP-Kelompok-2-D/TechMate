from rest_framework import serializers

from explorer.models import Laptop


class LaptopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Laptop
        fields = ["name", "cpu", "price", "ram_gb", "vram_gb", "storage_gb", "recommended_for"]
