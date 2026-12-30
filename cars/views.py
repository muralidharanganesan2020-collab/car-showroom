"""Views for the car showroom: home, inventory, detail and contact."""
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.templatetags.static import static
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import urlencode

from .forms import InquiryForm
from .models import Brand, Car, Inquiry

CARS_PER_PAGE = 9

SORT_OPTIONS = [
    ("newest", "Newest arrivals"),
    ("price_asc", "Price: low to high"),
    ("price_desc", "Price: high to low"),
]
SORT_MAP = {
    "newest": ("-created_at", "-pk"),
    "price_asc": ("price", "-created_at"),
    "price_desc": ("-price", "-created_at"),
}


def home(request):
    """Landing page with hero search, featured cars and brand showcase."""
    featured_cars = list(
        Car.objects.filter(is_available=True, is_featured=True)
        .select_related("brand")
        .order_by("-created_at")[:6]
    )
    brands = list(
        Brand.objects.annotate(
            available_count=Count("cars", filter=Q(cars__is_available=True))
        ).order_by("name")
    )
    context = {
        "featured_cars": featured_cars,
        "brands": brands,
        "available_count": Car.objects.filter(is_available=True).count(),
        "brand_count": len(brands),
        "featured_count": len(featured_cars),
    }
    return render(request, "cars/home.html", context)


def car_list(request):
    """Filterable, sortable and paginated inventory of available cars."""
    filters = {
        "q": request.GET.get("q", "").strip(),
        "brand": request.GET.get("brand", "").strip(),
        "fuel_type": request.GET.get("fuel_type", "").strip(),
        "transmission": request.GET.get("transmission", "").strip(),
        "body_type": request.GET.get("body_type", "").strip(),
        "max_price": request.GET.get("max_price", "").strip(),
        "sort": request.GET.get("sort", "newest").strip(),
    }
    if filters["sort"] not in SORT_MAP:
        filters["sort"] = "newest"

    cars = Car.objects.filter(is_available=True).select_related("brand")

    if filters["q"]:
        query = filters["q"]
        cars = cars.filter(
            Q(title__icontains=query)
            | Q(brand__name__icontains=query)
            | Q(color__icontains=query)
            | Q(description__icontains=query)
        )

    # Validate every filter so junk query-string values are ignored safely.
    if filters["brand"]:
        if filters["brand"].isdigit():
            cars = cars.filter(brand_id=int(filters["brand"]))
        else:
            filters["brand"] = ""

    valid_fuel = {choice[0] for choice in Car.FuelType.choices}
    if filters["fuel_type"] not in valid_fuel:
        filters["fuel_type"] = ""
    if filters["fuel_type"]:
        cars = cars.filter(fuel_type=filters["fuel_type"])

    valid_transmission = {choice[0] for choice in Car.Transmission.choices}
    if filters["transmission"] not in valid_transmission:
        filters["transmission"] = ""
    if filters["transmission"]:
        cars = cars.filter(transmission=filters["transmission"])

    valid_body = {choice[0] for choice in Car.BodyType.choices}
    if filters["body_type"] not in valid_body:
        filters["body_type"] = ""
    if filters["body_type"]:
        cars = cars.filter(body_type=filters["body_type"])

    if filters["max_price"]:
        try:
            max_price = Decimal(filters["max_price"])
            if max_price < 0:
                raise InvalidOperation
            cars = cars.filter(price__lte=max_price)
        except InvalidOperation:
            filters["max_price"] = ""

    cars = cars.order_by(*SORT_MAP[filters["sort"]])

    paginator = Paginator(cars, CARS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get("page"))

    brands = Brand.objects.annotate(
        available_count=Count("cars", filter=Q(cars__is_available=True))
    ).order_by("name")

    # Keep active filters when building pagination links.
    active_params = {key: value for key, value in filters.items() if value}
    querystring = urlencode(active_params)

    context = {
        "page_obj": page_obj,
        "paginator": paginator,
        "total_count": paginator.count,
        "filters": filters,
        "querystring": querystring,
        "brands": brands,
        "fuel_choices": Car.FuelType.choices,
        "transmission_choices": Car.Transmission.choices,
        "body_choices": Car.BodyType.choices,
        "sort_choices": SORT_OPTIONS,
        "has_active_filters": any(
            filters[key]
            for key in ("q", "brand", "fuel_type", "transmission", "body_type", "max_price")
        ),
        "active_filter_count": sum(
            1
            for key in ("q", "brand", "fuel_type", "transmission", "body_type", "max_price")
            if filters[key]
        ),
    }
    return render(request, "cars/car_list.html", context)


def car_detail(request, pk):
    """Car detail page with gallery, specs and a linked inquiry form."""
    car = get_object_or_404(
        Car.objects.select_related("brand").prefetch_related("gallery"),
        pk=pk,
    )

    if request.method == "POST":
        form = InquiryForm(request.POST)
        if form.is_valid():
            inquiry = form.save(commit=False)
            inquiry.car = car
            inquiry.save()
            first_name = inquiry.name.split()[0]
            if inquiry.inquiry_type == Inquiry.InquiryType.TEST_DRIVE:
                messages.success(
                    request,
                    f"Thanks, {first_name}! Your test-drive request for the "
                    f"{car.title} has been received. Our team will confirm your "
                    f"slot on {inquiry.preferred_date:%b %d, %Y} shortly.",
                )
            else:
                messages.success(
                    request,
                    f"Thanks, {first_name}! Your inquiry about the {car.title} "
                    f"has been received. A specialist will get back to you within "
                    f"one business day.",
                )
            detail_url = reverse("cars:car_detail", args=[car.pk])
            return redirect(f"{detail_url}?inquiry=success#inquiry")
    else:
        initial_type = (
            Inquiry.InquiryType.TEST_DRIVE
            if car.is_available
            else Inquiry.InquiryType.GENERAL
        )
        form = InquiryForm(initial={"inquiry_type": initial_type})

    # Build the gallery: main photo first, then every uploaded gallery image.
    gallery_urls = []
    if car.main_image:
        gallery_urls.append(car.main_image.url)
    gallery_urls.extend(image.image.url for image in car.gallery.all() if image.image)
    if not gallery_urls:
        gallery_urls.append(static("cars/images/fallback-car.jpg"))

    # Same-brand cars first, then top up with other available cars.
    related_cars = list(
        Car.objects.filter(is_available=True, brand=car.brand)
        .exclude(pk=car.pk)
        .select_related("brand")[:3]
    )
    if len(related_cars) < 3:
        excluded_ids = [car.pk] + [related.pk for related in related_cars]
        related_cars += list(
            Car.objects.filter(is_available=True)
            .exclude(pk__in=excluded_ids)
            .select_related("brand")[: 3 - len(related_cars)]
        )

    context = {
        "car": car,
        "form": form,
        "gallery_urls": gallery_urls,
        "related_cars": related_cars,
        "submitted": request.GET.get("inquiry") == "success",
    }
    return render(request, "cars/car_detail.html", context)


def contact(request):
    """Showroom details plus a general contact form stored as an Inquiry."""
    if request.method == "POST":
        form = InquiryForm(request.POST)
        if form.is_valid():
            inquiry = form.save(commit=False)
            inquiry.car = None
            inquiry.inquiry_type = Inquiry.InquiryType.GENERAL
            inquiry.preferred_date = None
            inquiry.save()
            first_name = inquiry.name.split()[0]
            messages.success(
                request,
                f"Thanks for reaching out, {first_name}! Your message has been "
                f"received and our showroom team will reply within one business day.",
            )
            return redirect(f"{reverse('cars:contact')}?sent=1#contact-form")
    else:
        form = InquiryForm(initial={"inquiry_type": Inquiry.InquiryType.GENERAL})

    return render(
        request,
        "cars/contact.html",
        {"form": form, "submitted": request.GET.get("sent") == "1"},
    )
