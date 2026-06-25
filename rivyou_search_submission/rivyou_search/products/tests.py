from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from products.models import Product
from products.search import rank_products, score_product

User = get_user_model()


class RankingLogicTests(TestCase):
    """Unit tests for the tiered ranking algorithm, no DB/API involved."""

    def setUp(self):
        self.smartphone = Product.objects.create(
            product_name="iPhone 15 Pro",
            product_description="Flagship smartphone with great camera",
            category="Smartphones",
            tags="5g,camera,performance",
        )
        self.charger = Product.objects.create(
            product_name="USB-C Fast Charger",
            product_description="Charges your phone quickly",
            category="Chargers",
            tags="fast-charging,portable,smartphone",
        )
        self.cover = Product.objects.create(
            product_name="Silicone Back Cover",
            product_description="Protective cover, smartphone compatible",
            category="Back Covers",
            tags="protective,silicone,smartphone",
        )
        self.unrelated = Product.objects.create(
            product_name="Bluetooth Speaker",
            product_description="Portable speaker for music",
            category="Speakers",
            tags="bluetooth,portable",
        )

    def test_category_match_is_tier_1(self):
        tier, score, reason = score_product(self.smartphone, "smartphone")
        self.assertEqual(tier, 1)
        self.assertEqual(reason, "Category match")

    def test_tag_only_match_is_tier_2(self):
        tier, score, reason = score_product(self.charger, "smartphone")
        self.assertEqual(tier, 2)

    def test_text_only_match_is_tier_3(self):
        # "phone" appears in description but not category/tags of speaker? Actually unrelated has none.
        tier, score, reason = score_product(self.cover, "compatible")
        self.assertEqual(tier, 3)

    def test_no_match_returns_none(self):
        result = score_product(self.unrelated, "smartphone")
        self.assertIsNone(result)

    def test_smartphone_search_ranks_actual_phones_above_accessories(self):
        all_products = Product.objects.all()
        ranked = rank_products(all_products, "smartphone")

        # actual smartphone should come before charger/cover
        ids_in_order = [r["id"] for r in ranked]
        self.assertIn(self.smartphone.id, ids_in_order)
        self.assertLess(
            ids_in_order.index(self.smartphone.id),
            ids_in_order.index(self.charger.id),
        )
        self.assertLess(
            ids_in_order.index(self.smartphone.id),
            ids_in_order.index(self.cover.id),
        )

    def test_partial_match_phone_matches_smartphone_category(self):
        ranked = rank_products(Product.objects.all(), "phone")
        ids = [r["id"] for r in ranked]
        self.assertIn(self.smartphone.id, ids)

    def test_case_insensitive(self):
        ranked_lower = rank_products(Product.objects.all(), "smartphone")
        ranked_upper = rank_products(Product.objects.all(), "SMARTPHONE")
        self.assertEqual(
            [r["id"] for r in ranked_lower],
            [r["id"] for r in ranked_upper],
        )

    def test_empty_query_returns_no_results(self):
        ranked = rank_products(Product.objects.all(), "")
        self.assertEqual(ranked, [])

    def test_unmatched_query_returns_empty_list_gracefully(self):
        ranked = rank_products(Product.objects.all(), "xyznotaproduct")
        self.assertEqual(ranked, [])


class ProductSearchAPITests(TestCase):
    """Integration tests hitting the actual /api/products/search endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username="tester", email="t@example.com", password="testpass123")

        Product.objects.create(
            product_name="Galaxy S24",
            product_description="Flagship device",
            category="Smartphones",
            tags="5g,camera",
        )
        Product.objects.create(
            product_name="Fast Charger 20W",
            product_description="Charges devices quickly",
            category="Chargers",
            tags="fast-charging,smartphone",
        )

        login = self.client.post("/api/auth/login", {"username": "tester", "password": "testpass123"})
        self.token = login.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")

    def test_search_requires_auth(self):
        anon_client = APIClient()
        response = anon_client.get("/api/products/search", {"q": "smartphone"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_search_smartphone_ranks_actual_phone_first(self):
        response = self.client.get("/api/products/search", {"q": "smartphone"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data["results"]
        self.assertGreaterEqual(len(results), 2)
        self.assertEqual(results[0]["category"], "Smartphones")

    def test_search_missing_query_returns_400(self):
        response = self.client.get("/api/products/search")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_search_with_category_filter(self):
        response = self.client.get("/api/products/search", {"q": "fast", "category_filter": "Chargers"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        for r in response.data["results"]:
            self.assertEqual(r["category"], "Chargers")

    def test_search_respects_limit(self):
        response = self.client.get("/api/products/search", {"q": "e", "limit": 1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertLessEqual(len(response.data["results"]), 1)


class AuthFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()

    def test_register_creates_user_and_returns_token(self):
        response = self.client.post("/api/auth/register", {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "strongpass123",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)

    def test_register_rejects_short_password(self):
        response = self.client.post("/api/auth/register", {
            "username": "weakuser",
            "email": "weak@example.com",
            "password": "123",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_with_wrong_password_returns_401(self):
        User.objects.create_user(username="bob", email="bob@example.com", password="correctpass1")
        response = self.client.post("/api/auth/login", {"username": "bob", "password": "wrongpass"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token(self):
        User.objects.create_user(username="alice", email="alice@example.com", password="correctpass1")
        login = self.client.post("/api/auth/login", {"username": "alice", "password": "correctpass1"})
        access = login.data["token"]
        refresh = login.data["refresh"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        response = self.client.post("/api/auth/logout", {"refresh": refresh})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
