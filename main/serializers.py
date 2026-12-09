from django.utils.html import strip_tags
from explorer.models import Laptop
from rest_framework import serializers

from main.models import Profile, Report

class ProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    class Meta:
        model = Profile
        fields = [
            'id', 'user','username', 'avatar', 'bio'
        ]
        read_only_fields = ["id"]

    def validate_bio(self, value):
        value = strip_tags(value).strip()

        return value

    # def validate_avatar(self, value):
    #     pass

class ReportSerializer(serializers.ModelSerializer):
    reporter_username = serializers.CharField(source="reporter.username", read_only=True)
    reported_username = serializers.CharField(source="reported_user.username", read_only=True)
    class Meta:
        model = Report
        fields = [
            'id', 'reporter', 'reported_user', 
            'description', 'created_at'
        ]
        read_only_fields = ["id", "reporter", "reported_user", "created_at"]

    def validate_description(self, value):
        value = strip_tags(value).strip()

        if not value:
            raise serializers.ValidationError("Description cannot be empty.")
        return value




class LaptopSerializer(serializers.ModelSerializer):
    class Meta:
        model = Laptop
        fields = [
            "name", "cpu", "price",
            "ram_gb", "vram_gb", "storage_gb",
            "recommended_for",
        ]
