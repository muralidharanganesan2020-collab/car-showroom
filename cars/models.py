"""Database models for the car showroom."""
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Brand(models.Model):
    """A car manufacturer / marque shown in the showroom."""

    name = models.CharField(max_length=80, unique=True)
    logo = models.ImageField(upload_to="brands/logos/", blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Car(models.Model):
    """A vehicle listed for sale in the showroom."""

    class FuelType(models.TextChoices):
        PETROL = "petrol", "Petrol"
        DIESEL = "diesel", "Diesel"
        ELECTRIC = "electric", "Electric"
        HYBRID = "hybrid", "Hybrid"

    class Transmission(models.TextChoices):
        AUTOMATIC = "automatic", "Automatic"
        MANUAL = "manual", "Manual"

    class BodyType(models.TextChoices):
        SEDAN = "sedan", "Sedan"
        SUV = "suv", "SUV"
        HATCHBACK = "hatchback", "Hatchback"
        COUPE = "coupe", "Coupe"
        CONVERTIBLE = "convertible", "Convertible"

    title = models.CharField(max_length=160)
    brand = models.ForeignKey(Brand, on_delete=models.PROTECT, related_name="cars")
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Asking price in USD.",
    )
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1900), MaxValueValidator(2100)]
    )
    mileage = models.PositiveIntegerField(help_text="Odometer reading in kilometres.")
    fuel_type = models.CharField(max_length=20, choices=FuelType.choices)
    transmission = models.CharField(max_length=20, choices=Transmission.choices)
    body_type = models.CharField(max_length=20, choices=BodyType.choices)
    engine_cc = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Engine displacement in cc. Leave blank for pure electric vehicles.",
    )
    color = models.CharField(max_length=50)
    description = models.TextField()
    is_featured = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)
    main_image = models.ImageField(upload_to="cars/main/%Y/%m/")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_available", "-created_at"]),
            models.Index(fields=["brand", "is_available"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.year})"

    def get_absolute_url(self):
        return reverse("cars:car_detail", args=[self.pk])

    @property
    def engine_label(self):
        """Human-friendly engine description (EVs have no displacement)."""
        return f"{self.engine_cc:,} cc" if self.engine_cc else "Electric motor"

    @property
    def is_electric(self):
        return self.fuel_type == self.FuelType.ELECTRIC

    @property
    def availability_label(self):
        return "Available" if self.is_available else "Sold / Reserved"


class CarImage(models.Model):
    """Additional gallery photos for a car."""

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="gallery")
    image = models.ImageField(upload_to="cars/gallery/%Y/%m/")

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"Gallery photo #{self.pk} for {self.car.title}"


class Inquiry(models.Model):
    """A general inquiry or test-drive request submitted from the website."""

    class InquiryType(models.TextChoices):
        GENERAL = "general", "General Inquiry"
        TEST_DRIVE = "test_drive", "Book a Test Drive"

    car = models.ForeignKey(
        Car,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=30)
    inquiry_type = models.CharField(
        max_length=20,
        choices=InquiryType.choices,
        default=InquiryType.GENERAL,
    )
    preferred_date = models.DateField(
        null=True,
        blank=True,
        help_text="Preferred test-drive date, if applicable.",
    )
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Inquiries"

    def __str__(self):
        subject = self.car.title if self.car else "General showroom inquiry"
        return f"{self.name} — {self.get_inquiry_type_display()} ({subject})"
