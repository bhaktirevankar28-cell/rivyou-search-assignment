from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView, ListAPIView, CreateAPIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from products.models import Product
from products.serializers import (
    ProductSerializer,
    ProductCreateSerializer,
    SearchResultSerializer,
)
from products.search import rank_products
from analytics.models import SearchLog


class ProductSearchView(APIView):
    """
    GET /api/products/search?q=<query>&limit=20&category_filter=Smartphones

    Runs the query against the whole catalog (optionally pre-filtered by
    category_filter), ranks it with the tiered relevance logic, then
    slices to `limit`. Also writes a SearchLog row so we can look at
    what people are actually searching for later.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            return Response(
                {"detail": "Query parameter 'q' is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            limit = int(request.query_params.get("limit", 20))
        except ValueError:
            return Response(
                {"detail": "'limit' must be an integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        limit = max(1, min(limit, 100))  # sane bounds

        category_filter = request.query_params.get("category_filter")

        queryset = Product.objects.all()
        if category_filter:
            queryset = queryset.filter(category__iexact=category_filter)

        ranked = rank_products(queryset, query)
        total_results = len(ranked)
        paged = ranked[:limit]

        # best-effort logging - a failure here shouldn't break search
        try:
            SearchLog.objects.create(
                user=request.user,
                query=query,
                result_count=total_results,
            )
        except Exception:
            pass

        serializer = SearchResultSerializer(paged, many=True)
        return Response({
            "query": query,
            "total_results": total_results,
            "results": serializer.data,
        })


class ProductDetailView(RetrieveAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    lookup_url_kwarg = "id"


class ProductByCategoryView(ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        category = self.kwargs["category"]
        return Product.objects.filter(category__iexact=category)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        if not queryset.exists():
            return Response(
                {"detail": f"No products found in category '{self.kwargs['category']}'."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return super().list(request, *args, **kwargs)


class ProductCreateView(CreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer
    permission_classes = [IsAuthenticated]
