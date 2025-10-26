from django.contrib import admin
from . models import Product,ProductImage,ProductVariant,ProductVariantImage,Category

admin.site.register(Product)
admin.site.register(ProductVariantImage)
admin.site.register(ProductVariant)
admin.site.register(ProductImage)
admin.site.register(Category)