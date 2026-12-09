from django.db.models import Avg, Count, Q
from django.utils.html import strip_tags
from rest_framework import serializers

from .models import ArticleBookmark, ArticleFeedback, TroubleshootingArticle


def _current_user(serializer):
    request = serializer.context.get('request')
    if request and request.user.is_authenticated:
        return request.user
    return None


class ArticleFeedbackSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source='user.username')
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = ArticleFeedback
        fields = [
            'id',
            'username',
            'is_solved',
            'actual_repair_cost',
            'comment',
            'created_at',
            'is_author',
        ]
        read_only_fields = ['id', 'username', 'created_at', 'is_author']

    def validate_comment(self, value):
        cleaned = strip_tags(value or '').strip()
        if not cleaned:
            raise serializers.ValidationError('Catatan pengalaman tidak boleh kosong.')
        return cleaned

    def get_is_author(self, obj):
        user = _current_user(self)
        return bool(user and obj.user_id == user.id)


class ArticleListSerializer(serializers.ModelSerializer):
    device_type_label = serializers.CharField(source='get_device_type_display', read_only=True)
    category_label = serializers.CharField(source='get_category_display', read_only=True)
    recommendation_label = serializers.CharField(source='get_recommendation_display', read_only=True)
    difficulty_label = serializers.CharField(source='get_difficulty_display', read_only=True)
    symptoms_preview = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()

    class Meta:
        model = TroubleshootingArticle
        fields = [
            'id',
            'slug',
            'title',
            'device_type',
            'device_type_label',
            'category',
            'category_label',
            'recommendation',
            'recommendation_label',
            'difficulty',
            'difficulty_label',
            'symptoms_preview',
            'estimated_cost_min',
            'estimated_cost_max',
            'helpful_count',
            'is_bookmarked',
        ]

    def get_symptoms_preview(self, obj):
        text = obj.symptoms or ''
        return text[:100] + '...' if len(text) > 100 else text

    def get_is_bookmarked(self, obj):
        bookmarked_ids = self.context.get('bookmarked_ids')
        if bookmarked_ids is not None:
            return obj.id in bookmarked_ids
        user = _current_user(self)
        return bool(user and obj.bookmarks.filter(user=user).exists())


class ArticleDetailSerializer(ArticleListSerializer):
    feedbacks = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()
    user_feedback = serializers.SerializerMethodField()

    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + [
            'symptoms',
            'causes',
            'step_by_step_solution',
            'when_to_replace',
            'related_forum_keyword',
            'created_at',
            'updated_at',
            'stats',
            'user_feedback',
            'feedbacks',
        ]

    def get_feedbacks(self, obj):
        feedbacks = obj.feedbacks.select_related('user').order_by('-created_at')
        return ArticleFeedbackSerializer(feedbacks, many=True, context=self.context).data

    def get_stats(self, obj):
        stats = obj.feedbacks.aggregate(
            avg_actual_cost=Avg('actual_repair_cost'),
            total_reviews=Count('id'),
            solved_count=Count('id', filter=Q(is_solved=True)),
        )
        total = stats['total_reviews'] or 0
        success_rate = int((stats['solved_count'] / total) * 100) if total else 0
        avg_cost = stats['avg_actual_cost']
        return {
            'total_reviews': total,
            'solved_count': stats['solved_count'] or 0,
            'success_rate': success_rate,
            'avg_actual_cost': int(avg_cost) if avg_cost else None,
        }

    def get_user_feedback(self, obj):
        user = _current_user(self)
        if not user:
            return None
        feedback = obj.feedbacks.filter(user=user).first()
        if not feedback:
            return None
        return ArticleFeedbackSerializer(feedback, context=self.context).data
