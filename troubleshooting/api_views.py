from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import ArticleBookmark, ArticleFeedback, TroubleshootingArticle
from .serializers import (
    ArticleDetailSerializer,
    ArticleFeedbackSerializer,
    ArticleListSerializer,
)


@api_view(['GET'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def article_list_api(request):
    """
    Daftar artikel troubleshooting.
    Query param (semua opsional):
      q          -> cari di judul, gejala, penyebab
      device     -> HP / LAPTOP / TABLET (artikel 'ALL' ikut tampil)
      category   -> BATTERY / DISPLAY / PERFORMANCE / THERMAL / HARDWARE
      bookmarked -> 'true' untuk hanya artikel yang di-bookmark (butuh login)
    """
    query = request.GET.get('q', '').strip()
    device = request.GET.get('device', '').strip().upper()
    category = request.GET.get('category', '').strip().upper()
    bookmarked_only = request.GET.get('bookmarked', '').lower() == 'true'

    articles = TroubleshootingArticle.objects.all().order_by('-created_at')

    if query:
        articles = articles.filter(
            Q(title__icontains=query)
            | Q(symptoms__icontains=query)
            | Q(causes__icontains=query)
        )
    if device:
        articles = articles.filter(device_type__in=[device, 'ALL'])
    if category:
        articles = articles.filter(category=category)

    bookmarked_ids = set()
    if request.user.is_authenticated:
        bookmarked_ids = set(
            ArticleBookmark.objects.filter(user=request.user).values_list('article_id', flat=True)
        )
        if bookmarked_only:
            articles = articles.filter(id__in=bookmarked_ids)
    elif bookmarked_only:
        articles = articles.none()

    serializer = ArticleListSerializer(
        articles,
        many=True,
        context={'request': request, 'bookmarked_ids': bookmarked_ids},
    )
    return Response(serializer.data)


@api_view(['GET'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def article_detail_api(request, slug):
    article = get_object_or_404(TroubleshootingArticle, slug=slug)
    serializer = ArticleDetailSerializer(article, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def toggle_bookmark_api(request, slug):
    article = get_object_or_404(TroubleshootingArticle, slug=slug)
    bookmark, created = ArticleBookmark.objects.get_or_create(user=request.user, article=article)
    if not created:
        bookmark.delete()
        return Response({'is_bookmarked': False, 'message': 'Dihapus dari Bookmark'})
    return Response({'is_bookmarked': True, 'message': 'Disimpan ke Bookmark'})


@api_view(['POST', 'DELETE'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def article_feedback_api(request, slug):
    """
    POST   -> kirim atau perbarui catatan pengalaman servis milik user (1 user 1 feedback).
    DELETE -> hapus catatan milik user sendiri.
    """
    article = get_object_or_404(TroubleshootingArticle, slug=slug)
    existing = ArticleFeedback.objects.filter(article=article, user=request.user).first()

    if request.method == 'DELETE':
        if not existing:
            return Response(
                {'detail': 'Kamu belum memiliki catatan pada artikel ini.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        existing.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    serializer = ArticleFeedbackSerializer(
        existing, data=request.data, context={'request': request}
    )
    if serializer.is_valid():
        serializer.save(article=article, user=request.user)
        return Response(
            serializer.data,
            status=status.HTTP_200_OK if existing else status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([AllowAny])
def mark_helpful_api(request, slug):
    """Menambah penghitung 'Panduan ini membantu'."""
    article = get_object_or_404(TroubleshootingArticle, slug=slug)
    article.helpful_count += 1
    article.save(update_fields=['helpful_count'])
    return Response({'helpful_count': article.helpful_count})
