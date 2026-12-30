"""Django admin configuration for the car showroom."""
from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from .models import Brand, Car, CarImage, Inquiry

admin.site.site_header = "APEX Motors — Showroom Admin"
admin.site.site_title = "APEX Motors Admin"
admin.site.index_title = "Showroom management"


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("logo_preview", "name", "car_count")
    search_fields = ("name",)
    list_per_page = 30

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_car_count=Count("cars"))

    @admin.display(description="Logo")
    def logo_preview(self, obj):
        if obj.logo:
            return format_html(
                '<img src="{}" alt="{} logo" '
                'style="height:38px;width:64px;object-fit:contain;'
                'background:#111827;border-radius:6px;padding:3px;" />',
                obj.logo.url,
                obj.name,
            )
        return "—"

    @admin.display(description="Cars", ordering="_car_count")
    def car_count(self, obj):
        return obj._car_count


class CarImageInline(admin.TabularInline):
    """Inline gallery uploader shown inside the Car change form."""

    model = CarImage
    extra = 1
    fields = ("image", "preview")
    readonly_fields = ("preview",)
    verbose_name = "Gallery photo"
    verbose_name_plural = "Gallery photos"

    @admin.display(description="Preview")
    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html(
                '<img src="{}" alt="Gallery preview" '
                'style="height:84px;width:128px;object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )
        return "Save the car first to preview uploaded photos."


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = (
        "thumbnail",
        "title",
        "brand",
        "price",
        "year",
        "fuel_type",
        "transmission",
        "body_type",
        "is_featured",
        "is_available",
        "created_at",
    )
    list_filter = (
        "brand",
        "fuel_type",
        "transmission",
        "body_type",
        "is_featured",
        "is_available",
        "created_at",
    )
    search_fields = ("title", "brand__name", "color", "description")
    list_editable = ("is_featured", "is_available")
    list_select_related = ("brand",)
    list_per_page = 20
    date_hierarchy = "created_at"
    save_on_top = True
    inlines = [CarImageInline]
    readonly_fields = ("created_at", "image_preview")
    fieldsets = (
        (
            "Vehicle overview",
            {"fields": ("title", "brand", "price", "year", "mileage")},
        ),
        (
            "Specifications",
            {"fields": ("fuel_type", "transmission", "body_type", "engine_cc", "color")},
        ),
        (
            "Listing & photos",
            {
                "fields": (
                    "description",
                    "main_image",
                    "image_preview",
                    "is_featured",
                    "is_available",
                )
            },
        ),
        ("Metadata", {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    @admin.display(description="Photo")
    def thumbnail(self, obj):
        if obj.main_image:
            return format_html(
                '<img src="{}" alt="{}" '
                'style="height:52px;width:84px;object-fit:cover;border-radius:8px;" />',
                obj.main_image.url,
                obj.title,
            )
        return "—"

    @admin.display(description="Current main image")
    def image_preview(self, obj):
        if obj.pk and obj.main_image:
            return format_html(
                '<img src="{}" alt="{}" '
                'style="max-height:200px;max-width:340px;border-radius:12px;'
                'object-fit:cover;" />',
                obj.main_image.url,
                obj.title,
            )
        return "No image uploaded yet."


@admin.register(CarImage)
class CarImageAdmin(admin.ModelAdmin):
    """Standalone gallery browser; uploads also work inline inside Car."""

    list_display = ("preview", "car", "car_brand", "file_name")
    list_filter = ("car__brand",)
    search_fields = ("car__title", "car__brand__name")
    list_select_related = ("car", "car__brand")
    autocomplete_fields = ("car",)
    list_per_page = 30

    @admin.display(description="Photo")
    def preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" alt="Gallery thumbnail" '
                'style="height:52px;width:84px;object-fit:cover;border-radius:8px;" />',
                obj.image.url,
            )
        return "—"

    @admin.display(description="Brand", ordering="car__brand__name")
    def car_brand(self, obj):
        return obj.car.brand.name

    @admin.display(description="File")
    def file_name(self, obj):
        return obj.image.name.rsplit("/", 1)[-1] if obj.image else "—"


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "email",
        "phone",
        "car",
        "inquiry_type",
        "preferred_date",
        "created_at",
    )
    list_filter = ("inquiry_type", "created_at", "preferred_date", "car__brand")
    search_fields = ("name", "email", "phone", "message", "car__title")
    list_select_related = ("car",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    fieldsets = (
        (
            "Contact",
            {"fields": ("name", "email", "phone", "inquiry_type", "preferred_date")},
        ),
        ("Request", {"fields": ("car", "message")}),
        ("Metadata", {"fields": ("created_at",)}),
    )
