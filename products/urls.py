# product/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # -------- CATEGORY CRUD -------- #
    path('category/', views.list_categories),
    path('category/add/', views.add_category),
    path('category/modify/<int:pk>/', views.modify_category),  # combined update/delete

    # -------- PRODUCT CRUD -------- #
    path('product/', views.list_products),
    path('product/add/', views.add_product),
    path('product/<int:pk>/', views.get_product),
    path('product/modify/<int:pk>/', views.modify_product),  # combined update/delete

    # Product Images
    path('product/images/<int:product_id>/', views.manage_product_images, name='manage_product_images'),

    # -------- PRODUCT VARIANTS CRUD -------- #
    path('<int:product_id>/variants/', views.list_variants, name='list_variants'),
    path('<int:product_id>/variants/add/', views.add_variant, name='add_variant'),
    path('variants/modify/<int:variant_id>/', views.modify_variant, name='modify_variant'),  # combined

    # Variant Images
    path('variant/images/<int:variant_id>/', views.manage_variant_images, name='manage_variant_images'),

]
