# carts/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Cart
    path('cart/', views.view_cart),
    path('cart/add/', views.add_to_cart),
    path('cart/item/<int:item_id>/', views.modify_cart_item),

    # Wishlist
   path('wishlist/', views.wishlist_view, name='wishlist'),
]
