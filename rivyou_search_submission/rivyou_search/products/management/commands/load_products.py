import csv
from pathlib import Path

from django.core.management.base import BaseCommand
from django.conf import settings

from products.models import Product

DEFAULT_CSV_PATH = Path(settings.BASE_DIR) / "products" / "data" / "products_data.csv"


class Command(BaseCommand):
    help = "Loads products_data.csv into the Product table. Wipes existing rows first."

    def add_arguments(self, parser):
        parser.add_argument(
            "--file",
            type=str,
            default=str(DEFAULT_CSV_PATH),
            help="Path to the CSV file to import",
        )
        parser.add_argument(
            "--no-wipe",
            action="store_true",
            help="Don't delete existing products before loading",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["file"])
        if not csv_path.exists():
            self.stderr.write(self.style.ERROR(f"CSV not found at {csv_path}"))
            return

        if not options["no_wipe"]:
            deleted, _ = Product.objects.all().delete()
            self.stdout.write(f"Cleared {deleted} existing product rows")

        products_to_create = []
        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                products_to_create.append(
                    Product(
                        product_name=row["product_name"].strip(),
                        product_description=row.get("product_description", "").strip(),
                        category=row["category"].strip(),
                        tags=row.get("tags", "").strip(),
                    )
                )

        # bulk_create in chunks - 1000 rows is small but this is the right
        # habit for when the catalog grows
        Product.objects.bulk_create(products_to_create, batch_size=500)

        self.stdout.write(
            self.style.SUCCESS(f"Loaded {len(products_to_create)} products from {csv_path.name}")
        )
