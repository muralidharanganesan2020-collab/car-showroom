"""Populate the showroom with polished demo cars, brands and gallery photos.

Usage:
    python manage.py seed_demo
    python manage.py seed_demo --fresh

Photos come from the bundled ``cars/static/cars/seed`` folder (Unsplash demo
photography), so the command works without an internet connection. Brand
emblems are generated locally with Pillow.
"""
from datetime import timedelta
from io import BytesIO
from pathlib import Path
import shutil

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

from cars.models import Brand, Car, CarImage, Inquiry

SEED_DIR = Path(__file__).resolve().parents[2] / "static" / "cars" / "seed"

BRAND_CODES = {
    "BMW": "BMW",
    "Mercedes-AMG": "AMG",
    "Porsche": "P",
    "Tesla": "T",
    "Ford": "F",
    "Chevrolet": "C",
    "Land Rover": "LR",
    "Hyundai": "H",
    "Fiat": "500",
    "Ferrari": "F",
}

CARS = [
    {
        "brand": "BMW",
        "title": "BMW M4 Competition",
        "price": "79900.00",
        "year": 2024,
        "mileage": 4200,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 2993,
        "color": "Toronto Red",
        "is_featured": True,
        "is_available": True,
        "image": "bmw_m4.jpg",
        "description": (
            "A pointed, track-bred coupe that doubles as a composed grand tourer. "
            "This M4 Competition pairs the 3.0-litre twin-turbo straight-six with "
            "an eight-speed M Steptronic gearbox, carbon-backed heated seats and "
            "the M Driver's Package. Finished in Toronto Red over black Merino "
            "leather, it has covered just 4,200 km and comes with a full BMW "
            "service history."
        ),
    },
    {
        "brand": "BMW",
        "title": "BMW M5 Competition",
        "price": "94500.00",
        "year": 2022,
        "mileage": 18500,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.SEDAN,
        "engine_cc": 4395,
        "color": "Alpine White",
        "is_featured": False,
        "is_available": True,
        "image": "bmw_m5.jpg",
        "description": (
            "The original super-sedan, refined. A 4.4-litre twin-turbo V8 delivers "
            "617 hp through an eight-speed automatic and M xDrive, yet the cabin "
            "stays quiet enough for long highway days. Specified with the Bowers & "
            "Wilkins sound system, soft-close doors and 20-inch forged wheels."
        ),
    },
    {
        "brand": "Mercedes-AMG",
        "title": "Mercedes-AMG GT 63 4MATIC+ Coupe",
        "price": "118900.00",
        "year": 2021,
        "mileage": 22000,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 3982,
        "color": "Obsidian Black",
        "is_featured": True,
        "is_available": True,
        "image": "amg_gt.jpg",
        "gallery_extras": ["amg_gt_alt.jpg"],
        "description": (
            "Hand-built in Affalterbach, this AMG GT 63 blends long-distance "
            "luxury with a 4.0-litre biturbo V8 and fully variable all-wheel "
            "drive. The cabin features Nappa leather, Burmester surround sound and "
            "AMG performance seats. A recent major service and fresh tyres make "
            "it ready for immediate delivery."
        ),
    },
    {
        "brand": "Porsche",
        "title": "Porsche 911 Carrera S",
        "price": "139500.00",
        "year": 2023,
        "mileage": 8900,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 2981,
        "color": "Agate Grey",
        "is_featured": True,
        "is_available": True,
        "image": "porsche_911.jpg",
        "gallery_extras": ["porsche_911_alt.jpg"],
        "description": (
            "The 992-generation Carrera S is the benchmark sports coupe: 443 hp "
            "from a 3.0-litre twin-turbo flat-six, an eight-speed PDK and "
            "razor-sharp steering. This low-mileage example is finished in Agate "
            "Grey Metallic with a black leather interior, Sport Chrono package, "
            "panoramic roof and sports exhaust."
        ),
    },
    {
        "brand": "Tesla",
        "title": "Tesla Model 3 Long Range",
        "price": "38900.00",
        "year": 2024,
        "mileage": 6200,
        "fuel_type": Car.FuelType.ELECTRIC,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.SEDAN,
        "engine_cc": None,
        "color": "Pearl White",
        "is_featured": True,
        "is_available": True,
        "image": "tesla_model3.jpg",
        "gallery_extras": ["tesla_model3_alt.jpg"],
        "description": (
            "Dual-motor all-wheel drive, around 600 km of range and access to the "
            "Tesla Supercharger network. The refreshed Model 3 adds a quieter "
            "cabin, ventilated front seats and ambient lighting. One owner, "
            "accident-free, with the balance of the factory battery warranty."
        ),
    },
    {
        "brand": "Ford",
        "title": "Ford Mustang Shelby GT500",
        "price": "89900.00",
        "year": 2020,
        "mileage": 14800,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 5163,
        "color": "Magnetic Grey",
        "is_featured": True,
        "is_available": True,
        "image": "mustang_gt500.jpg",
        "description": (
            "A 760 hp supercharged 5.2-litre V8, a seven-speed dual-clutch "
            "transmission and a chassis developed for the drag strip and circuit "
            "alike. This GT500 is optioned with the Carbon Fibre Track Pack, "
            "Recaro seats and Bang & Olufsen audio. Collector-grade and fully "
            "documented."
        ),
    },
    {
        "brand": "Chevrolet",
        "title": "Chevrolet Camaro 2SS Coupe",
        "price": "46900.00",
        "year": 2022,
        "mileage": 12400,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 6162,
        "color": "Riverside Blue",
        "is_featured": False,
        "is_available": True,
        "image": "camaro_ss.jpg",
        "description": (
            "Naturally aspirated 6.2-litre V8 muscle with the 10-speed automatic, "
            "dual-mode exhaust and magnetic ride control. The 2SS trim adds "
            "leather-appointed heated and ventilated seats, a head-up display and "
            "Bose audio. Striking Riverside Blue over black."
        ),
    },
    {
        "brand": "Land Rover",
        "title": "Land Rover Range Rover Sport HSE",
        "price": "72500.00",
        "year": 2021,
        "mileage": 34000,
        "fuel_type": Car.FuelType.DIESEL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.SUV,
        "engine_cc": 2997,
        "color": "Santorini Black",
        "is_featured": False,
        "is_available": True,
        "image": "range_rover_sport.jpg",
        "description": (
            "Effortless long-distance luxury with a torque-rich 3.0-litre diesel "
            "and smooth eight-speed automatic. HSE specification includes air "
            "suspension, Meridian audio, panoramic roof, heated seats throughout "
            "and a full dealer service history."
        ),
    },
    {
        "brand": "Hyundai",
        "title": "Hyundai i30 N Performance",
        "price": "34900.00",
        "year": 2023,
        "mileage": 9700,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.MANUAL,
        "body_type": Car.BodyType.HATCHBACK,
        "engine_cc": 1998,
        "color": "Engine Red",
        "is_featured": False,
        "is_available": True,
        "image": "hyundai_i30n.jpg",
        "description": (
            "A proper old-school hot hatch: 280 hp turbo four, six-speed manual, "
            "rev-matching, an electronic limited-slip differential and a crackling "
            "variable exhaust. Practical enough for daily duty, with a 5-star "
            "safety rating and remaining factory warranty."
        ),
    },
    {
        "brand": "Ford",
        "title": "Ford Explorer Limited",
        "price": "49800.00",
        "year": 2022,
        "mileage": 27600,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.SUV,
        "engine_cc": 2296,
        "color": "Star White",
        "is_featured": False,
        "is_available": True,
        "image": "ford_explorer.jpg",
        "description": (
            "Seven-seat family transport with a 300 hp turbocharged EcoBoost "
            "engine and intelligent four-wheel drive. The Limited trim brings "
            "leather upholstery, a 12.3-inch touchscreen, B&O sound, heated "
            "steering wheel and a hands-free power tailgate."
        ),
    },
    {
        "brand": "Fiat",
        "title": "Fiat 500 Lounge",
        "price": "18900.00",
        "year": 2022,
        "mileage": 16200,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.MANUAL,
        "body_type": Car.BodyType.HATCHBACK,
        "engine_cc": 999,
        "color": "Celestial Blue",
        "is_featured": False,
        "is_available": True,
        "image": "fiat_500.jpg",
        "description": (
            "Compact, charming and endlessly parkable. This 500 Lounge pairs its "
            "retro silhouette with a frugal 1.0-litre mild-hybrid engine, a "
            "7-inch infotainment display, panoramic glass roof and two-tone "
            "leather-style interior. Ideal first car or city runabout."
        ),
    },
    {
        "brand": "Ferrari",
        "title": "Ferrari LaFerrari",
        "price": "3450000.00",
        "year": 2016,
        "mileage": 3200,
        "fuel_type": Car.FuelType.HYBRID,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.COUPE,
        "engine_cc": 6262,
        "color": "Rosso Corsa",
        "is_featured": True,
        "is_available": True,
        "image": "ferrari_laferrari.jpg",
        "description": (
            "One of only 499 examples of Maranello's definitive hybrid hypercar. "
            "A 6.3-litre V12 and Formula 1-derived HY-KERS system produce 963 hp, "
            "good for 0–100 km/h in under three seconds. This car is presented in "
            "Rosso Corsa with a Nero Alcantara interior and full Ferrari Classiche "
            "documentation. Enquiries are handled privately by appointment."
        ),
    },
    {
        "brand": "Porsche",
        "title": "Porsche Panamera Turbo S",
        "price": "109900.00",
        "year": 2020,
        "mileage": 31500,
        "fuel_type": Car.FuelType.PETROL,
        "transmission": Car.Transmission.AUTOMATIC,
        "body_type": Car.BodyType.SEDAN,
        "engine_cc": 3996,
        "color": "Jet Black Metallic",
        "is_featured": False,
        "is_available": False,
        "image": "porsche_panamera.jpg",
        "description": (
            "A 620 hp four-door grand tourer currently reserved by a client. "
            "Kept here as an example of the high-specification Panamera Turbo S "
            "models we regularly source. Register your interest and we will "
            "notify you when a similar build becomes available."
        ),
    },
]


class Command(BaseCommand):
    help = "Seed the database with demo brands, cars, gallery images and inquiries."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fresh",
            action="store_true",
            help="Delete existing showroom data (and uploaded media) before seeding.",
        )

    def handle(self, *args, **options):
        if options["fresh"]:
            Inquiry.objects.all().delete()
            CarImage.objects.all().delete()
            Car.objects.all().delete()
            Brand.objects.all().delete()
            shutil.rmtree(Path(settings.MEDIA_ROOT) / "cars", ignore_errors=True)
            shutil.rmtree(Path(settings.MEDIA_ROOT) / "brands", ignore_errors=True)
            # Reset SQLite auto-increment counters so a fresh seed always
            # starts at #1 (keeps /cars/1/ ... /cars/13/ links predictable).
            if connection.vendor == "sqlite":
                with connection.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM sqlite_sequence WHERE name IN "
                        "('cars_brand', 'cars_car', 'cars_carimage', 'cars_inquiry')"
                    )
            self.stdout.write(self.style.WARNING("Cleared existing showroom data."))

        images_created = 0

        # 1. Brands + generated emblems
        brands = {}
        for brand_name in BRAND_CODES:
            brand, _ = Brand.objects.get_or_create(name=brand_name)
            brands[brand_name] = brand
            if not brand.logo:
                brand.logo.save(
                    f"{brand_name.lower().replace(' ', '-')}.png",
                    ContentFile(self._make_brand_logo(brand_name)),
                    save=True,
                )

        # 2. Cars + gallery
        for item in CARS:
            image_path = SEED_DIR / item["image"]
            if not image_path.exists():
                self.stderr.write(
                    self.style.ERROR(f"Missing seed photo: {image_path}. Skipping {item['title']}.")
                )
                continue

            car, created = Car.objects.update_or_create(
                title=item["title"],
                brand=brands[item["brand"]],
                defaults={
                    "price": item["price"],
                    "year": item["year"],
                    "mileage": item["mileage"],
                    "fuel_type": item["fuel_type"],
                    "transmission": item["transmission"],
                    "body_type": item["body_type"],
                    "engine_cc": item["engine_cc"],
                    "color": item["color"],
                    "description": item["description"],
                    "is_featured": item["is_featured"],
                    "is_available": item["is_available"],
                },
            )

            if created or not car.main_image:
                car.main_image.save(
                    f"{image_path.stem}.jpg",
                    ContentFile(image_path.read_bytes()),
                    save=True,
                )
                images_created += 1

            if not car.gallery.exists():
                extras = [SEED_DIR / name for name in item.get("gallery_extras", [])]
                for k, (filename, data) in enumerate(
                    self._gallery_photos(image_path, extras), start=1
                ):
                    photo = CarImage(car=car)
                    photo.image.save(filename, ContentFile(data), save=True)
                    images_created += 1

            status = "created" if created else "updated"
            self.stdout.write(f"  [{status}] {car.title}")

        # 3. A couple of realistic inquiries so the admin panel is not empty.
        if not Inquiry.objects.exists():
            Inquiry.objects.create(
                car=Car.objects.filter(title="Porsche 911 Carrera S").first(),
                name="Jordan Blake",
                email="jordan.blake@example.com",
                phone="+1 (512) 555-0142",
                inquiry_type=Inquiry.InquiryType.TEST_DRIVE,
                preferred_date=timezone.localdate() + timedelta(days=10),
                message="I'd love to drive the 911 on Saturday morning. Is a trade-in valuation for my 2019 Cayman possible on the day?",
            )
            Inquiry.objects.create(
                car=None,
                name="Priya Nair",
                email="priya.nair@example.com",
                phone="+1 (512) 555-0177",
                inquiry_type=Inquiry.InquiryType.GENERAL,
                message="Do you arrange nationwide delivery and extended warranties on the Tesla Model 3?",
            )

        total_cars = Car.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo showroom ready: {total_cars} cars, {Brand.objects.count()} brands, "
                f"{Inquiry.objects.count()} inquiries, {images_created} new image files."
            )
        )

    # ------------------------------------------------------------------ helpers
    def _gallery_photos(self, main_image_path, extras, total=3):
        """Return ``(filename, jpeg_bytes)`` tuples: extra real photos + crops."""
        photos = []
        for extra in extras:
            if extra.exists() and len(photos) < total:
                photos.append((f"{extra.stem}-gallery.jpg", extra.read_bytes()))

        source = Image.open(main_image_path).convert("RGB")
        width, height = source.size

        # Two different close-up crops give every car a complete gallery.
        variants = [
            ("detail-front.jpg", (0.10, 0.12, 0.90, 0.92), 1.04),
            ("detail-rear.jpg", (0.02, 0.20, 0.76, 0.95), 1.10),
        ]
        for suffix, (l, t, r, b), brightness in variants:
            if len(photos) >= total:
                break
            cropped = source.crop(
                (int(width * l), int(height * t), int(width * r), int(height * b))
            ).resize((1280, 860), Image.Resampling.LANCZOS)
            cropped = ImageEnhance.Brightness(cropped).enhance(brightness)
            buffer = BytesIO()
            cropped.save(buffer, format="JPEG", quality=86, optimize=True)
            photos.append((f"{main_image_path.stem}-{suffix}", buffer.getvalue()))
        return photos

    def _make_brand_logo(self, brand_name):
        """Draw a clean metallic monogram emblem (RGBA PNG) for a brand."""
        size = 320
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)

        draw.ellipse((8, 8, size - 8, size - 8), fill=(17, 23, 32, 255), outline=(148, 163, 184, 255), width=7)
        draw.ellipse((26, 26, size - 26, size - 26), outline=(225, 29, 72, 255), width=4)
        draw.ellipse((42, 42, size - 42, size - 42), fill=(11, 15, 21, 255))

        code = BRAND_CODES.get(brand_name, brand_name[:2].upper())
        font = self._fit_font(code, max_width=190, max_size=104)
        bbox = draw.textbbox((0, 0), code, font=font)
        x = (size - (bbox[2] - bbox[0])) / 2 - bbox[0]
        y = (size - (bbox[3] - bbox[1])) / 2 - bbox[1]
        draw.text((x, y), code, font=font, fill=(241, 245, 249, 255))

        buffer = BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        return buffer.getvalue()

    @staticmethod
    def _fit_font(text, max_width, max_size):
        fonts = [
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        ]
        font_path = next((path for path in fonts if Path(path).exists()), None)
        for size in range(max_size, 18, -2):
            try:
                font = (
                    ImageFont.truetype(font_path, size)
                    if font_path
                    else ImageFont.load_default(size=size)
                )
            except TypeError:
                font = ImageFont.load_default()
            bbox = font.getbbox(text)
            if (bbox[2] - bbox[0]) <= max_width:
                return font
        return font
