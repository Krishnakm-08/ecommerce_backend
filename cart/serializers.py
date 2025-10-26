# carts/serializers.py
from rest_framework import serializers
from .models import Cart, CartItem, Wishlist

class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    variant_name = serializers.SerializerMethodField()
    price = serializers.SerializerMethodField()  # price per item
    total_price = serializers.SerializerMethodField()  # price * quantity

    class Meta:
        model = CartItem
        fields = ['id', 'product', 'product_name', 'variant', 'variant_name', 'quantity', 'price', 'total_price']

    def get_variant_name(self, obj):
        if obj.variant:
            return f"{obj.variant.color}"  # you can customize if variant has size etc.
        return None

    def get_price(self, obj):
        return float(obj.product.price)

    def get_total_price(self, obj):
        return float(obj.product.price * obj.quantity)

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'user', 'items', 'total']

    def get_total(self, obj):
        return float(sum(item.product.price * item.quantity for item in obj.items.all()))


class WishlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'product']
