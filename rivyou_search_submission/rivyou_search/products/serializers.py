from rest_framework import serializers
from products.models import Product


class ProductSerializer(serializers.ModelSerializer):
    tags = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "product_name",
            "product_description",
            "category",
            "tags",
        ]

    def get_tags(self, obj):
        return obj.tag_list


class ProductCreateSerializer(serializers.ModelSerializer):
    # accepts tags as a list on input, e.g. ["5g", "camera"]
    tags = serializers.ListField(child=serializers.CharField(), required=False)

    class Meta:
        model = Product
        fields = ["id", "product_name", "product_description", "category", "tags"]

    def create(self, validated_data):
        tags = validated_data.pop("tags", [])
        validated_data["tags"] = ",".join(tags)
        return Product.objects.create(**validated_data)


class SearchResultSerializer(serializers.Serializer):
    """
    Used only for the /search endpoint, where we attach computed
    relevance_score and rank_reason on top of the plain product fields.
    """
    id = serializers.IntegerField()
    product_name = serializers.CharField()
    product_description = serializers.CharField()
    category = serializers.CharField()
    tags = serializers.ListField(child=serializers.CharField())
    relevance_score = serializers.FloatField()
    rank_reason = serializers.CharField()
