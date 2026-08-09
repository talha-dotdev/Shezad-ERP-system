from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardResultsPagination(PageNumberPagination):
    """
    Shared list-endpoint pagination so every module (Customers, and every
    module after it) returns the same envelope shape instead of each app
    rolling its own. Response shape:

        {
            "count": 132,
            "total_pages": 7,
            "page": 1,
            "page_size": 20,
            "next": "http://.../?page=2",
            "previous": null,
            "results": [ ... ]
        }

    Callers can request a different page size with `?page_size=`, capped
    at `max_page_size` so a client can't force an unbounded query.
    """

    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response(
            {
                "count": self.page.paginator.count,
                "total_pages": self.page.paginator.num_pages,
                "page": self.page.number,
                "page_size": self.get_page_size(self.request),
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            }
        )
