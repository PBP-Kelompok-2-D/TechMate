from django.urls import path
from marketplace.views import (
    contact,
    create_item_json,
    delete,
    detail,
    edit,
    items,
    new,
    new_conversation,
    show_json,
    show_json_by_id,
    show_market,
)

app_name = "marketplace"

urlpatterns = [
    path("", show_market, name="show_market"),
    path("items/", items, name="items"),
    path("contact/", contact, name="contact"),
    path("new/", new, name="new"),
    path("<int:pk>/", detail, name="detail"),
    path("<int:pk>/delete/", delete, name="delete"),
    path("<int:pk>/edit/", edit, name="edit"),
    path("<int:item_pk>/conversation/", new_conversation, name="new_conversation"),
    path("json/", show_json, name="show_json"),
    path("json/<int:pk>/", show_json_by_id, name="show_json_by_id"),
    path("json/create/", create_item_json, name="create_item_json"),
]