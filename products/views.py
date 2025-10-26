from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny,IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from .models import Product, Category, ProductVariant,ProductImage,ProductVariantImage
from .serializers import ProductSerializer, CategorySerializer, ProductVariantSerializer


# -------- CATEGORY CRUD -------- #

@api_view(['GET'])
@permission_classes([AllowAny])
def list_categories(request):
    """Anyone (buyer, seller, guest) can view categories"""
    categories = Category.objects.all()
    serializer = CategorySerializer(categories, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAdminUser])
def add_category(request):
    """Only Admin can add categories"""
    serializer = CategorySerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAdminUser])
def modify_category(request, pk):
    """Only Admin can modify or delete categories"""
    try:
        category = Category.objects.get(pk=pk)
    except Category.DoesNotExist:
        return Response({"error": "Category not found"}, status=status.HTTP_404_NOT_FOUND)

    if request.method in ['PUT', 'PATCH']:
        serializer = CategorySerializer(category, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    category.delete()
    return Response({"message": "Category deleted successfully"}, status=status.HTTP_204_NO_CONTENT)

# -------- PRODUCT CRUD (SELLER ONLY) -------- #
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_product(request):
    if request.user.role != 'seller':
        return Response({"error": "Only sellers can add products"}, status=status.HTTP_403_FORBIDDEN)

    serializer = ProductSerializer(data=request.data, context={'request': request})
    if serializer.is_valid():
        product = serializer.save()

        # Save images
        images = request.FILES.getlist('images')
        for img in images:
            ProductImage.objects.create(product=product, images=img)

        # Refresh product from DB to include related images
        product.refresh_from_db()
        return Response(ProductSerializer(product).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)



@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def modify_product(request, pk):
    try:
        product = Product.objects.get(pk=pk, owner=request.user)
    except Product.DoesNotExist:
        return Response({"error": "Product not found or not yours"}, status=status.HTTP_404_NOT_FOUND)

    if request.method in ['PUT', 'PATCH']:
        serializer = ProductSerializer(product, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    product.delete()
    return Response({"message": "Product deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_products(request):
    products = Product.objects.all().order_by('-created_at')
    serializer = ProductSerializer(products, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_product(request, pk):
    try:
        product = Product.objects.get(pk=pk)
    except Product.DoesNotExist:
        return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
    serializer = ProductSerializer(product)
    return Response(serializer.data)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_product_images(request, product_id):
    """
    POST: Add product images
    DELETE: Delete product images
    Only owner (seller) can modify
    """
    try:
        product = Product.objects.get(id=product_id, owner=request.user)
    except Product.DoesNotExist:
        return Response({"error": "Product not found or not yours"}, status=status.HTTP_404_NOT_FOUND)

    # --- Add images ---
    if request.method == 'POST':
        images = request.FILES.getlist('images')
        if not images:
            return Response({"error": "No images provided"}, status=status.HTTP_400_BAD_REQUEST)

        for img in images:
            ProductImage.objects.create(product=product, images=img)

        return Response({"message": f"{len(images)} images added successfully"}, status=status.HTTP_201_CREATED)

    # --- Delete images ---
    elif request.method == 'DELETE':
        image_ids = request.data.getlist_





# -------- PRODUCT VARIANT CRUD (SELLER ONLY) -------- #

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_variant(request, product_id):
    if request.user.role != 'seller':
        return Response({"error": "Only sellers can add variants"}, status=status.HTTP_403_FORBIDDEN)

    try:
        product = Product.objects.get(id=product_id, owner=request.user)
    except Product.DoesNotExist:
        return Response({"error": "Product not found or not yours"}, status=status.HTTP_404_NOT_FOUND)

    data = request.data.copy()
    data['product'] = product.id
    serializer = ProductVariantSerializer(data=data, context={'request': request})
    
    if serializer.is_valid():
        variant = serializer.save()

        # ✅ Save uploaded variant images
        images = request.FILES.getlist('images')
        for img in images:
            ProductVariantImage.objects.create(variant=variant, images=img)

        # ✅ After saving variant images, check if product has no image
        #    If not, assign the first variant image as product image
        from .serializers import ProductSerializer
        product.refresh_from_db()
        ProductSerializer().assign_first_variant_image(product)  # ✅ main fix here

        # ✅ Refresh variant to include new images before returning
        variant.refresh_from_db()

        return Response(
            ProductVariantSerializer(variant, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





@api_view(['PUT', 'PATCH', 'DELETE'])
@permission_classes([IsAuthenticated])
def modify_variant(request, variant_id):
    try:
        variant = ProductVariant.objects.get(id=variant_id, product__owner=request.user)
    except ProductVariant.DoesNotExist:
        return Response({"error": "Variant not found or not yours"}, status=status.HTTP_404_NOT_FOUND)

    if request.method in ['PUT', 'PATCH']:
        serializer = ProductVariantSerializer(variant, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # DELETE
    variant.delete()
    return Response({"message": "Variant deleted successfully"}, status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([AllowAny])
def list_variants(request, product_id):
    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return Response({"error": "Product not found"}, status=status.HTTP_404_NOT_FOUND)

    variants = ProductVariant.objects.filter(product=product)
    serializer = ProductVariantSerializer(variants, many=True)
    return Response(serializer.data)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def manage_variant_images(request, variant_id):
    """
    POST: Add variant images
    DELETE: Delete variant images
    Only owner (seller) of the product can modify
    """
    try:
        variant = ProductVariant.objects.get(id=variant_id, product__owner=request.user)
    except ProductVariant.DoesNotExist:
        return Response({"error": "Variant not found or not yours"}, status=status.HTTP_404_NOT_FOUND)

    # --- Add images ---
    if request.method == 'POST':
        images = request.FILES.getlist('images')
        if not images:
            return Response({"error": "No images provided"}, status=status.HTTP_400_BAD_REQUEST)

        for img in images:
            ProductVariantImage.objects.create(variant=variant, images=img)

        return Response({"message": f"{len(images)} images added successfully"}, status=status.HTTP_201_CREATED)

    # --- Delete images ---
    elif request.method == 'DELETE':
        image_ids = request.data.getlist('image_ids')  # ✅ use getlist for form-data
        if not image_ids:
            return Response({"error": "No image IDs provided"}, status=status.HTTP_400_BAD_REQUEST)

        deleted_count = 0
        for img_id in image_ids:
            try:
                img = ProductVariantImage.objects.get(id=img_id, variant=variant)
                img.delete()
                deleted_count += 1
            except ProductVariantImage.DoesNotExist:
                continue

        return Response({"message": f"{deleted_count} images deleted successfully"}, status=status.HTTP_200_OK)
