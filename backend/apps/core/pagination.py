"""
Pagination producing the frontend contract shape:

    { "count": int, "next": url|null, "previous": url|null, "results": [...] }

Combined with the EnvelopeJSONRenderer, a list endpoint returns:
    { "success": true, "data": { count, next, previous, results }, "message": "OK", "errors": null }

which the frontend `apiList` -> `apiRequest<Paginated<T>>` expects.
"""

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class EnvelopePageNumberPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            }
        )
