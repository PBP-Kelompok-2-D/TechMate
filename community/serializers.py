from django.utils.text import slugify
from rest_framework import serializers
from .models import Blog, Comment, Review


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source='author.username')
    is_author = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            'id',
            'author',
            'content',
            'date_posted',
            'parent',
            'is_author',
            'replies',
        ]
        read_only_fields = ['id', 'author', 'date_posted', 'is_author', 'replies']

    def get_is_author(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.author_id == request.user.id)

    def get_replies(self, obj):
        children = obj.replies.all().order_by('date_posted')
        return CommentSerializer(children, many=True, context=self.context).data


class BlogSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source='author.username')
    description = serializers.CharField(max_length=355, required=False, allow_blank=True, allow_null=True)
    upvotes_count = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    is_upvoted = serializers.SerializerMethodField()
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = Blog
        fields = [
            'id',
            'slug',
            'title',
            'author',
            'description',
            'content',
            'published_date_time',
            'upvotes_count',
            'comments_count',
            'is_upvoted',
            'is_author',
        ]
        read_only_fields = [
            'id',
            'slug',
            'author',
            'published_date_time',
            'upvotes_count',
            'comments_count',
            'is_upvoted',
            'is_author',
        ]

    def validate_title(self, value):
        new_slug = slugify(value)
        if not new_slug:
            raise serializers.ValidationError("Judul harus mengandung huruf atau angka.")
        qs_title = Blog.objects.filter(title__iexact=value)
        qs_slug = Blog.objects.filter(slug=new_slug)
        if self.instance:
            qs_title = qs_title.exclude(pk=self.instance.pk)
            qs_slug = qs_slug.exclude(pk=self.instance.pk)
        if qs_title.exists() or qs_slug.exists():
            raise serializers.ValidationError("Judul thread sudah digunakan.")
        return value

    def get_upvotes_count(self, obj):
        return obj.upvoted_by.count()

    def get_comments_count(self, obj):
        return obj.comments.count()

    def get_is_upvoted(self, obj):
        request = self.context.get('request')
        return bool(
            request
            and request.user.is_authenticated
            and obj.upvoted_by.filter(id=request.user.id).exists()
        )

    def get_is_author(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.author_id == request.user.id)


class BlogDetailSerializer(BlogSerializer):
    comments = serializers.SerializerMethodField()

    class Meta(BlogSerializer.Meta):
        fields = BlogSerializer.Meta.fields + ['comments']

    def get_comments(self, obj):
        top_comments = obj.comments.filter(parent__isnull=True).order_by('date_posted')
        return CommentSerializer(top_comments, many=True, context=self.context).data


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source='author.username')
    is_author = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id',
            'device_name',
            'author',
            'rating',
            'is_durable',
            'review_text',
            'created_at',
            'is_author',
        ]
        read_only_fields = ['id', 'author', 'created_at', 'is_author']

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating harus di antara 1 sampai 5.")
        return value

    def get_is_author(self, obj):
        request = self.context.get('request')
        return bool(request and request.user.is_authenticated and obj.author_id == request.user.id)