# product/serializers.py
from rest_framework import serializers
from .models import Category, Product, ProductVariant, ProductImage, ProductVariantImage

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class ProductImageSerializer(serializers.ModelSerializer):
    images= serializers.ImageField(required=False) 
    class Meta:
        model = ProductImage
        fields = ['id', 'images']


class ProductVariantImageSerializer(serializers.ModelSerializer):
    images = serializers.ImageField(required=False)

    class Meta:
        model = ProductVariantImage
        fields = ['id', 'images']



class ProductVariantSerializer(serializers.ModelSerializer):
    images = ProductVariantImageSerializer(many=True, required=False)

    class Meta:
        model = ProductVariant
        fields = ['id', 'color', 'stock', 'images', 'product']

    def create(self, validated_data):
        images_data = validated_data.pop('images', [])
        variant = ProductVariant.objects.create(**validated_data)
        for img_data in images_data:
            ProductVariantImage.objects.create(variant=variant, **img_data)
        return variant


class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, required=False)
    variants = ProductVariantSerializer(many=True, required=False)

    class Meta:
        model = Product
        fields = ['id', 'owner', 'category', 'name', 'description', 'price', 'stock', 'images', 'variants']
        read_only_fields = ['owner']

    def create(self, validated_data):
        request = self.context['request']
        validated_data['owner'] = request.user

        images_data = validated_data.pop('images', [])
        variants_data = validated_data.pop('variants', [])

        product = Product.objects.create(**validated_data)

        # Product-level images
        for img_data in images_data:
            ProductImage.objects.create(product=product, **img_data)

        # Variants and their images
        for variant_data in variants_data:
            variant_images_data = variant_data.pop('images', [])
            variant = ProductVariant.objects.create(product=product, **variant_data)
            for img_data in variant_images_data:
                ProductVariantImage.objects.create(variant=variant, **img_data)

        # Auto-copy first variant image if product has no images
        self.assign_first_variant_image(product)
        return product

    def update(self, instance, validated_data):
        images_data = validated_data.pop('images', [])
        variants_data = validated_data.pop('variants', [])

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        # Optionally add new product images
        for img_data in images_data:
            ProductImage.objects.create(product=instance, **img_data)

        # Optionally update/create variants
        for variant_data in variants_data:
            variant_images_data = variant_data.pop('images', [])
            variant_id = variant_data.get('id')
            if variant_id:
                variant = ProductVariant.objects.get(id=variant_id, product=instance)
                for attr, value in variant_data.items():
                    setattr(variant, attr, value)
                variant.save()
            else:
                variant = ProductVariant.objects.create(product=instance, **variant_data)

            for img_data in variant_images_data:
                ProductVariantImage.objects.create(variant=variant, **img_data)

        # Ensure main product has at least one image from variants
        self.assign_first_variant_image(instance)
        return instance

    def assign_first_variant_image(self, product):
        """If product has no images, copy the first variant image as the main image."""
        if not product.images.exists() and product.variants.exists():
            first_variant = product.variants.first()
            if first_variant.images.exists():
                first_variant_image = first_variant.images.first().images
                ProductImage.objects.create(product=product, images=first_variant_image)
