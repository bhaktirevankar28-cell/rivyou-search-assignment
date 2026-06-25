from django.urls import path
from products.views import (
    ProductSearchView,
    ProductDetailView,
    ProductByCategoryView,
    ProductCreateView,
)

urlpatterns = [
    # NOTE: /search must come before /<id> or Django will try to treat
    # "search" as an id lookup.
    path("search", ProductSearchView.as_view(), name="product-search"),
    path("category/<str:category>", ProductByCategoryView.as_view(), name="product-by-category"),
    path("<int:id>", ProductDetailView.as_view(), name="product-detail"),
    path("", ProductCreateView.as_view(), name="product-create"),
]
