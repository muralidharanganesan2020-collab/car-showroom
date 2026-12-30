"""Automated tests for the car showroom."""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Brand, Car, CarImage, Inquiry


class ShowroomTestData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.bmw = Brand.objects.create(name="BMW")
        cls.tesla = Brand.objects.create(name="Tesla")
        cls.porsche = Brand.objects.create(name="Porsche")

        cls.m4 = Car.objects.create(
            title="BMW M4 Competition",
            brand=cls.bmw,
            price=Decimal("79900.00"),
            year=2024,
            mileage=4200,
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            body_type=Car.BodyType.COUPE,
            engine_cc=2993,
            color="Toronto Red",
            description="A track-bred coupe.",
            is_featured=True,
            main_image="cars/main/m4.jpg",
        )
        cls.m5 = Car.objects.create(
            title="BMW M5 Competition",
            brand=cls.bmw,
            price=Decimal("94500.00"),
            year=2022,
            mileage=18500,
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            body_type=Car.BodyType.SEDAN,
            engine_cc=4395,
            color="Alpine White",
            description="A super sedan.",
            main_image="cars/main/m5.jpg",
        )
        cls.model3 = Car.objects.create(
            title="Tesla Model 3 Long Range",
            brand=cls.tesla,
            price=Decimal("38900.00"),
            year=2024,
            mileage=6200,
            fuel_type=Car.FuelType.ELECTRIC,
            transmission=Car.Transmission.AUTOMATIC,
            body_type=Car.BodyType.SEDAN,
            engine_cc=None,
            color="Pearl White",
            description="An electric daily driver.",
            is_featured=True,
            main_image="cars/main/model3.jpg",
        )
        cls.panamera = Car.objects.create(
            title="Porsche Panamera Turbo S",
            brand=cls.porsche,
            price=Decimal("109900.00"),
            year=2020,
            mileage=31500,
            fuel_type=Car.FuelType.PETROL,
            transmission=Car.Transmission.AUTOMATIC,
            body_type=Car.BodyType.SEDAN,
            engine_cc=3996,
            color="Jet Black",
            description="Reserved grand tourer.",
            is_available=False,
            main_image="cars/main/panamera.jpg",
        )
        cls.gallery_photo = CarImage.objects.create(
            car=cls.m4, image="cars/gallery/m4-detail.jpg"
        )


class PageTests(ShowroomTestData):
    def test_home_page_shows_featured_available_cars_only(self):
        response = self.client.get(reverse("cars:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "BMW M4 Competition")
        self.assertContains(response, "Tesla Model 3 Long Range")
        self.assertNotContains(response, "Porsche Panamera Turbo S")
        self.assertEqual(response.context["available_count"], 3)

    def test_contact_page_renders(self):
        response = self.client.get(reverse("cars:contact"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Send us a message")

    def test_car_detail_page_renders_gallery_and_specs(self):
        response = self.client.get(self.m4.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "BMW M4 Competition")
        self.assertContains(response, "2,993 cc")
        self.assertEqual(len(response.context["gallery_urls"]), 2)
        self.assertContains(response, "Book a test drive")

    def test_electric_car_shows_electric_motor_label(self):
        self.assertEqual(self.model3.engine_label, "Electric motor")
        response = self.client.get(self.model3.get_absolute_url())
        self.assertContains(response, "Electric motor")

    def test_unavailable_car_detail_has_reserved_badge(self):
        response = self.client.get(self.panamera.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sold / Reserved")

    def test_missing_car_returns_404(self):
        response = self.client.get(reverse("cars:car_detail", args=[99999]))
        self.assertEqual(response.status_code, 404)


class InventoryTests(ShowroomTestData):
    def test_list_only_shows_available_cars(self):
        response = self.client.get(reverse("cars:car_list"))
        self.assertEqual(response.status_code, 200)
        titles = [car.title for car in response.context["page_obj"].object_list]
        self.assertIn("BMW M4 Competition", titles)
        self.assertNotIn("Porsche Panamera Turbo S", titles)
        self.assertEqual(response.context["total_count"], 3)

    def test_filter_by_brand(self):
        response = self.client.get(reverse("cars:car_list"), {"brand": self.bmw.pk})
        titles = [car.title for car in response.context["page_obj"].object_list]
        self.assertEqual(sorted(titles), ["BMW M4 Competition", "BMW M5 Competition"])

    def test_filter_by_fuel_type(self):
        response = self.client.get(reverse("cars:car_list"), {"fuel_type": "electric"})
        titles = [car.title for car in response.context["page_obj"].object_list]
        self.assertEqual(titles, ["Tesla Model 3 Long Range"])

    def test_filter_by_transmission_and_body_type(self):
        response = self.client.get(
            reverse("cars:car_list"), {"transmission": "manual"}
        )
        self.assertEqual(response.context["total_count"], 0)

        response = self.client.get(reverse("cars:car_list"), {"body_type": "coupe"})
        titles = [car.title for car in response.context["page_obj"].object_list]
        self.assertEqual(titles, ["BMW M4 Competition"])

    def test_filter_by_max_price(self):
        response = self.client.get(reverse("cars:car_list"), {"max_price": "50000"})
        titles = [car.title for car in response.context["page_obj"].object_list]
        self.assertEqual(titles, ["Tesla Model 3 Long Range"])

    def test_invalid_filter_values_are_ignored(self):
        response = self.client.get(
            reverse("cars:car_list"),
            {"brand": "abc", "fuel_type": "steam", "max_price": "cheap"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_count"], 3)
        self.assertEqual(response.context["filters"]["fuel_type"], "")

    def test_search_matches_title_brand_and_colour(self):
        response = self.client.get(reverse("cars:car_list"), {"q": "tesla"})
        self.assertEqual(response.context["total_count"], 1)
        response = self.client.get(reverse("cars:car_list"), {"q": "Toronto"})
        self.assertEqual(response.context["total_count"], 1)

    def test_sort_by_price_ascending_and_descending(self):
        response = self.client.get(reverse("cars:car_list"), {"sort": "price_asc"})
        prices = [car.price for car in response.context["page_obj"].object_list]
        self.assertEqual(prices, sorted(prices))

        response = self.client.get(reverse("cars:car_list"), {"sort": "price_desc"})
        prices = [car.price for car in response.context["page_obj"].object_list]
        self.assertEqual(prices, sorted(prices, reverse=True))

    def test_empty_state(self):
        response = self.client.get(reverse("cars:car_list"), {"q": "no-such-car"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No cars match those filters")

    def test_pagination_and_page_two(self):
        # Add enough available cars to spill onto a second page (9 per page).
        for index in range(8):
            Car.objects.create(
                title=f"Extra Car {index}",
                brand=self.bmw,
                price=Decimal("20000.00") + index,
                year=2021,
                mileage=1000 + index,
                fuel_type=Car.FuelType.PETROL,
                transmission=Car.Transmission.MANUAL,
                body_type=Car.BodyType.HATCHBACK,
                engine_cc=1998,
                color="Grey",
                description="Extra test car.",
                main_image=f"cars/main/extra-{index}.jpg",
            )
        response = self.client.get(reverse("cars:car_list"))
        self.assertEqual(len(response.context["page_obj"].object_list), 9)
        self.assertTrue(response.context["page_obj"].has_next())

        response = self.client.get(reverse("cars:car_list"), {"page": 2})
        self.assertEqual(len(response.context["page_obj"].object_list), 2)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_querystring_keeps_filters_for_pagination(self):
        response = self.client.get(
            reverse("cars:car_list"), {"fuel_type": "petrol", "sort": "price_asc"}
        )
        self.assertIn("fuel_type=petrol", response.context["querystring"])
        self.assertIn("sort=price_asc", response.context["querystring"])


class InquiryTests(ShowroomTestData):
    def test_test_drive_booking_is_saved_and_linked_to_car(self):
        preferred = (timezone.localdate() + timedelta(days=3)).isoformat()
        response = self.client.post(
            self.m4.get_absolute_url(),
            {
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "phone": "+1 512 555 0123",
                "inquiry_type": "test_drive",
                "preferred_date": preferred,
                "message": "Morning please.",
            },
        )
        self.assertRedirects(
            response,
            self.m4.get_absolute_url() + "?inquiry=success#inquiry",
            fetch_redirect_response=False,
        )
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.car, self.m4)
        self.assertEqual(inquiry.inquiry_type, Inquiry.InquiryType.TEST_DRIVE)
        self.assertEqual(inquiry.preferred_date.isoformat(), preferred)

    def test_test_drive_requires_preferred_date(self):
        response = self.client.post(
            self.m4.get_absolute_url(),
            {
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "phone": "+1 512 555 0123",
                "inquiry_type": "test_drive",
                "preferred_date": "",
                "message": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Inquiry.objects.exists())
        self.assertFormError(
            response.context["form"],
            "preferred_date",
            "Please choose a preferred date for your test drive.",
        )

    def test_test_drive_rejects_past_date(self):
        past = (timezone.localdate() - timedelta(days=1)).isoformat()
        response = self.client.post(
            self.m4.get_absolute_url(),
            {
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "phone": "+1 512 555 0123",
                "inquiry_type": "test_drive",
                "preferred_date": past,
                "message": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Inquiry.objects.exists())
        self.assertIn("preferred_date", response.context["form"].errors)

    def test_general_inquiry_on_car_clears_any_preferred_date(self):
        future = (timezone.localdate() + timedelta(days=5)).isoformat()
        response = self.client.post(
            self.m4.get_absolute_url(),
            {
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "phone": "+1 512 555 0123",
                "inquiry_type": "general",
                "preferred_date": future,
                "message": "Is finance available?",
            },
        )
        self.assertEqual(response.status_code, 302)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.car, self.m4)
        self.assertIsNone(inquiry.preferred_date)
        self.assertEqual(inquiry.inquiry_type, Inquiry.InquiryType.GENERAL)

    def test_invalid_detail_submission_shows_errors(self):
        response = self.client.post(
            self.m4.get_absolute_url(),
            {
                "name": "A",
                "email": "not-an-email",
                "phone": "",
                "inquiry_type": "general",
                "message": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Inquiry.objects.exists())
        self.assertIn("email", response.context["form"].errors)
        self.assertIn("name", response.context["form"].errors)
        self.assertIn("phone", response.context["form"].errors)

    def test_contact_form_saves_general_inquiry_without_car(self):
        response = self.client.post(
            reverse("cars:contact"),
            {
                "inquiry_type": "general",
                "name": "Priya Nair",
                "email": "priya@example.com",
                "phone": "+1 512 555 0177",
                "message": "Do you offer nationwide delivery?",
            },
        )
        self.assertRedirects(
            response,
            reverse("cars:contact") + "?sent=1#contact-form",
            fetch_redirect_response=False,
        )
        inquiry = Inquiry.objects.get()
        self.assertIsNone(inquiry.car)
        self.assertEqual(inquiry.inquiry_type, Inquiry.InquiryType.GENERAL)
        self.assertIsNone(inquiry.preferred_date)

    def test_contact_form_always_forces_general_type(self):
        future = (timezone.localdate() + timedelta(days=5)).isoformat()
        response = self.client.post(
            reverse("cars:contact"),
            {
                "inquiry_type": "test_drive",
                "name": "Priya Nair",
                "email": "priya@example.com",
                "phone": "+1 512 555 0177",
                "preferred_date": future,
                "message": "Trying to smuggle a test drive into contact.",
            },
        )
        self.assertEqual(response.status_code, 302)
        inquiry = Inquiry.objects.get()
        self.assertEqual(inquiry.inquiry_type, Inquiry.InquiryType.GENERAL)
        self.assertIsNone(inquiry.preferred_date)


class ModelTests(ShowroomTestData):
    def test_str_methods(self):
        self.assertEqual(str(self.bmw), "BMW")
        self.assertEqual(str(self.m4), "BMW M4 Competition (2024)")
        self.assertIn("Gallery photo", str(self.gallery_photo))

    def test_inquiry_str(self):
        inquiry = Inquiry.objects.create(
            car=self.m4,
            name="Alex Morgan",
            email="alex@example.com",
            phone="+1 512 555 0123",
            inquiry_type=Inquiry.InquiryType.TEST_DRIVE,
        )
        self.assertIn("Alex Morgan", str(inquiry))
        self.assertIn("Book a Test Drive", str(inquiry))
        self.assertIn("BMW M4 Competition", str(inquiry))


class AdminTests(ShowroomTestData):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.admin_user = get_user_model().objects.create_superuser(
            username="admin", email="admin@example.com", password="test-password-123"
        )

    def setUp(self):
        self.client.force_login(self.admin_user)

    def test_admin_pages_load(self):
        urls = [
            reverse("admin:index"),
            reverse("admin:cars_brand_changelist"),
            reverse("admin:cars_car_changelist"),
            reverse("admin:cars_car_change", args=[self.m4.pk]),
            reverse("admin:cars_carimage_changelist"),
            reverse("admin:cars_inquiry_changelist"),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_car_change_page_contains_gallery_inline(self):
        response = self.client.get(
            reverse("admin:cars_car_change", args=[self.m4.pk])
        )
        self.assertContains(response, "Gallery photos")
        self.assertContains(response, "cars/gallery/m4-detail.jpg")
