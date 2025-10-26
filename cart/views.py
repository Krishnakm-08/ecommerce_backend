from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import Cart, CartItem, Wishlist
from .serializers import CartSerializer, CartItemSerializer, WishlistSerializer
from products.models import Product, ProductVariant

# Helper function to restrict to customers only
def is_customer(user):
    return hasattr(user, "role") and user.role == "customer"

# ---------------- CART ----------------
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def view_cart(request):
    if not is_customer(request.user):
        return Response({"error": "Only customers can view the cart"}, status=status.HTTP_403_FORBIDDEN)

    cart, _ = Cart.objects.get_or_create(user=request.user)
    serializer = CartSerializer(cart)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_to_cart(request):
    if not is_customer(request.user):
        return Response({"error": "Only customers can add to cart"}, status=status.HTTP_403_FORBIDDEN)

    product_id = request.data.get('product')
    variant_id = request.data.get('variant')
    quantity = request.data.get('quantity', 1)

    # 🔹 Ensure quantity is a valid positive integer
    try:
        quantity = int(quantity)
        if quantity <= 0:
            return Response({"error": "Quantity must be greater than zero"}, status=status.HTTP_400_BAD_REQUEST)
    except (ValueError, TypeError):
        return Response({"error": "Invalid quantity"}, status=status.HTTP_400_BAD_REQUEST)

    # 🔹 Validate Product
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

    # 🔹 Validate Variant (if provided)
    variant = None
    if variant_id:
        try:
            variant = ProductVariant.objects.get(id=variant_id, product=product)
        except ProductVariant.DoesNotExist:
            return Response({"error": "Variant not found for this product"}, status=status.HTTP_404_NOT_FOUND)

    # 🔹 Determine available stock
    if variant:
        available_stock = int(variant.stock)
        item_name = f"{product.name} - {variant.color}"
    else:
        available_stock = int(product.stock)
        item_name = product.name

    if available_stock <= 0:
        return Response({"error": f"{item_name} is out of stock"}, status=status.HTTP_400_BAD_REQUEST)

    # 🔹 Get or create user's cart
    cart, _ = Cart.objects.get_or_create(user=request.user)

    # 🔹 Get or create CartItem
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        variant=variant,
        defaults={'quantity': 0}
    )

    # 🔹 Calculate new quantity
    new_quantity = cart_item.quantity + quantity

    # ✅ STRICT STOCK VALIDATION
    if new_quantity > available_stock:
        return Response(
            {"error": f"Cannot add {quantity} units. Only {available_stock - cart_item.quantity} more available for {item_name}."},
            status=status.HTTP_400_BAD_REQUEST
        )

    # 🔹 Update quantity safely
    cart_item.quantity = new_quantity
    cart_item.save()

    serializer = CartItemSerializer(cart_item)
    return Response(serializer.data, status=status.HTTP_201_CREATED)



@api_view(['PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def modify_cart_item(request, item_id):
    if not is_customer(request.user):
        return Response({"error": "Only customers can modify the cart"}, status=status.HTTP_403_FORBIDDEN)

    try:
        item = CartItem.objects.get(id=item_id, cart__user=request.user)
    except CartItem.DoesNotExist:
        return Response({"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method == 'PATCH':
        # ✅ Ensure quantity is a valid positive integer
        try:
            quantity = int(request.data.get('quantity', item.quantity))
            if quantity <= 0:
                return Response({"error": "Quantity must be greater than zero"}, status=status.HTTP_400_BAD_REQUEST)
        except (ValueError, TypeError):
            return Response({"error": "Invalid quantity"}, status=status.HTTP_400_BAD_REQUEST)

        # 🔹 Determine available stock
        if item.variant:
            available_stock = int(item.variant.stock)
            item_name = f"{item.product.name} - {item.variant.color}"
        else:
            available_stock = int(item.product.stock)
            item_name = item.product.name

        # ✅ STRICT STOCK VALIDATION
        if quantity > available_stock:
            return Response(
                {"error": f"Cannot set quantity to {quantity}. Only {available_stock} units available for {item_name}."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 🔹 Update safely
        item.quantity = quantity
        item.save()
        serializer = CartItemSerializer(item)
        return Response(serializer.data)

    elif request.method == 'DELETE':
        item.delete()
        return Response({"message": "Item removed from cart"}, status=status.HTTP_204_NO_CONTENT)



# ---------------- WISHLIST ----------------
@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def wishlist_view(request):
    if not is_customer(request.user):
        return Response({"error": "Only customers can access wishlist"}, status=status.HTTP_403_FORBIDDEN)

    # --- GET: View Wishlist ---
    if request.method == 'GET':
        wishlist = Wishlist.objects.filter(user=request.user)
        serializer = WishlistSerializer(wishlist, many=True)
        return Response(serializer.data)

    # --- POST: Add or Toggle Wishlist Item ---
    elif request.method == 'POST':
        product_id = request.data.get('product')
        if not product_id:
            return Response({"error": "Product ID is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            product = Product.objects.get(id=product_id)
        except Product.DoesNotExist:
            return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

        wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
        if not created:
            wishlist_item.delete()
            return Response({"message": "Removed from wishlist"}, status=status.HTTP_200_OK)

        serializer = WishlistSerializer(wishlist_item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    # --- DELETE: Remove Wishlist Item ---
    elif request.method == 'DELETE':
        product_id = request.data.get('product')
        if not product_id:
            return Response({"error": "Product ID is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            item = Wishlist.objects.get(user=request.user, product_id=product_id)
            item.delete()
            return Response({"message": "Removed from wishlist"}, status=status.HTTP_204_NO_CONTENT)
        except Wishlist.DoesNotExist:
            return Response({"error": "Wishlist item not found"}, status=status.HTTP_404_NOT_FOUND)
