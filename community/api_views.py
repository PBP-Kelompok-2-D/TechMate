from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from .models import Blog, Comment, Review
from .serializers import (
    BlogDetailSerializer,
    BlogSerializer,
    CommentSerializer,
    ReviewSerializer,
)


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticatedOrReadOnly])
def thread_list_create_api(request):
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        blogs = Blog.objects.all().order_by('-published_date_time')
        if query:
            blogs = blogs.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(content__icontains=query)
            )
        serializer = BlogSerializer(blogs, many=True, context={'request': request})
        return Response(serializer.data)

    serializer = BlogSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save(author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'PATCH', 'DELETE'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticatedOrReadOnly])
def thread_detail_api(request, slug):
    blog = get_object_or_404(Blog, slug=slug)

    if request.method == 'GET':
        serializer = BlogDetailSerializer(blog, context={'request': request})
        return Response(serializer.data)

    if blog.author_id != request.user.id:
        return Response(
            {'detail': 'Kamu tidak memiliki izin untuk mengubah thread ini.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    if request.method == 'PATCH':
        serializer = BlogDetailSerializer(
            blog, data=request.data, partial=True, context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    blog.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def upvote_thread_api(request, slug):
    blog = get_object_or_404(Blog, slug=slug)
    if blog.upvoted_by.filter(id=request.user.id).exists():
        blog.upvoted_by.remove(request.user)
        upvoted = False
    else:
        blog.upvoted_by.add(request.user)
        upvoted = True

    return Response({
        'upvoted': upvoted,
        'upvotes_count': blog.upvoted_by.count(),
    })


@api_view(['POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def add_comment_api(request, slug):
    blog = get_object_or_404(Blog, slug=slug)
    serializer = CommentSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        parent_obj = None
        parent_id = request.data.get('parent_id')
        if parent_id is not None:
            parent_obj = get_object_or_404(Comment, id=parent_id, CommentPost=blog)

        serializer.save(
            CommentPost=blog,
            author=request.user,
            parent=parent_obj,
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET', 'POST'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticatedOrReadOnly])
def review_list_create_api(request):
    if request.method == 'GET':
        query = request.GET.get('q', '').strip()
        reviews = Review.objects.all().order_by('-created_at')
        if query:
            reviews = reviews.filter(device_name__icontains=query)
        serializer = ReviewSerializer(reviews, many=True, context={'request': request})
        return Response(serializer.data)

    serializer = ReviewSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        serializer.save(author=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['DELETE'])
@authentication_classes([TokenAuthentication, SessionAuthentication])
@permission_classes([IsAuthenticated])
def review_delete_api(request, review_id):
    review = get_object_or_404(Review, id=review_id)
    if review.author_id != request.user.id:
        return Response(
            {'detail': 'Kamu tidak memiliki izin untuk menghapus review ini.'},
            status=status.HTTP_403_FORBIDDEN,
        )
    review.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)