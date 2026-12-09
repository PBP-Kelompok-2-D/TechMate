from django.shortcuts import get_object_or_404, render, redirect
from marketplace.models import Category, Item, Conversation, ConversationMessage
from django.contrib.auth.decorators import login_required
from marketplace.forms import NewItemForm, EditItemForm, ConversationMessageForm
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST
import json

def _get_item_owner(item: Item):
    # Menyesuaikan bila model Item memakai atribut `created_by` atau `user`
    if hasattr(item, "created_by"):
        return item.created_by
    return getattr(item, "user", None)


def _set_item_owner(item: Item, user):
    if hasattr(item, "created_by"):
        item.created_by = user
    elif hasattr(item, "user"):
        item.user = user


def _serialize_item(item: Item) -> dict:
    owner = _get_item_owner(item)
    return {
        "id": str(item.id),
        "name": item.name,
        "price": item.price,
        "description": item.description,
        "category": item.category.name if hasattr(item.category, "name") else str(item.category),
        "is_sold": getattr(item, "is_sold", False),
        "user": owner.id if owner else None,
    }

# Create your views here.
def show_market(request):
    items = Item.objects.filter(is_sold=False)[0:6]
    categories = Category.objects.all()
    
    return render(request, 'market.html',{
                'category': categories,
                  'items': items,
                    }  )

def contact(request):

    return render(request, 'templates/contact.html')

def items(request):
    item = Item.objects.filter(is_sold=False)

    return render(request, 'templates/items.html', {
        'items': item,
    })

def detail(request, pk):
    item = get_object_or_404(Item, pk=pk)
    related_items = Item.objects.filter(category=item.category, is_sold=False).exclude(pk=pk)[0:3]

    return render(request, 'detail_item.html', {
        'item' : item,
        'related_item' : related_items,
    })

@login_required
def new(request):
    categories = Category.objects.all()

    if request.method == "POST":
        form = NewItemForm(request.POST, request.FILES)

        if form.is_valid():
            item = form.save(commit=False)
            item.created_by = request.user
            item.save()

            return redirect('marketplace:detail', pk=item.id)
    else:
        form = NewItemForm()

    return render(request, 'form.html', {
        'form' : form,
        'categories': categories, # Kirim variabel categories ke template
        'title' : 'New item',
    })

@login_required
def delete(request, pk):
    if request.method == "POST":
        item = get_object_or_404(Item, pk=pk, created_by=request.user)
        item.delete()
        return redirect('marketplace:index', pk=item.id)

@login_required
def edit(request, pk):
    item = get_object_or_404(Item, pk=pk)

    if item.created_by != request.user:
        return redirect('marketplace:show_market')

    if request.method == "POST":
        form = EditItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            return redirect('marketplace:detail', pk=item.id)
    else:
        form = EditItemForm(instance=item)

    return render(request, 'form.html', {
        'form': form,
        'title': 'Edit item',
    })

@login_required
def delete(request, pk):
    item = get_object_or_404(Item, pk=pk)

    if item.created_by == request.user:
        item.delete()
    
    # WAJIB menggunakan redirect agar kembali ke halaman market dan tidak merusak tampilan
    return redirect('marketplace:show_market')

def new_conversation(request, item_pk):
    item = get_object_or_404(Item, pk=item_pk)

    if item.created_by == request.user:
        return redirect('index.html')

    conversations = Conversation.objects.filter(item=item).filter(members__in=[request.user.id])

    if conversations:
        pass

    if request.method == "POST":
        form = ConversationMessageForm(request.POST)

        if form.is_valid():
            conversation = Conversation.objects.create(item=item)
            conversation.members.add(request.user)
            conversation.members.add(item.created_by)
            conversation.save()

            conversation_message = form.save(commit=False)
            conversation_message.conversation = conversation
            conversation_message.created_by = request.user
            conversation_message.save()

            return redirect('marketplace:detail', pk=item_pk)

    else:
        form = ConversationMessageForm()

    return render(request, 'templates/contact.html', {
        'form' : form,
    })

@require_GET
def show_json(request):
    queryset = Item.objects.filter(is_sold=False)
    category = request.GET.get("category")
    if category:
        queryset = queryset.filter(category=category)

    data = [_serialize_item(item) for item in queryset]
    return JsonResponse(data, safe=False)


@require_GET
def show_json_by_id(request, pk):
    item = get_object_or_404(Item, pk=pk)
    return JsonResponse(_serialize_item(item))


@csrf_exempt
@require_POST
def create_item_json(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    name = (payload.get("name") or "").strip()
    description = (payload.get("description") or "").strip()
    category_value = payload.get("category") or "smartphone"

    try:
        price = int(payload.get("price"))
    except (TypeError, ValueError):
        return JsonResponse({"detail": "Price must be an integer"}, status=400)

    if not name or price < 0:
        return JsonResponse(
            {"detail": "Name is required and price must be >= 0"},
            status=400,
        )

    item = Item(
        name=name,
        price=price,
        description=description,
    )
    if hasattr(item, "category"):
        category_field = Item._meta.get_field("category")
        if getattr(category_field, "related_model", None) is Category:
            category_obj = Category.objects.filter(name=category_value).first()
            if category_obj:
                item.category = category_obj
        else:
            item.category = category_value

    if request.user.is_authenticated:
        _set_item_owner(item, request.user)

    item.save()
    return JsonResponse(_serialize_item(item), status=201)