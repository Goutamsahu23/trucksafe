
import logging

from django.db import connection, DatabaseError
from django.utils import timezone

from rest_framework.decorators import (
    api_view,
    throttle_classes,
)
from rest_framework.response import Response
from rest_framework import status

logger = logging.getLogger(__name__)


@api_view(["GET"])
@throttle_classes([])
def health_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return Response(
            {
                "status": "healthy",
                "service": "TruckSafe API",
                "version": "1.0.0",
                "database": "connected",
                "timestamp": timezone.now().isoformat(),
            },
            status=status.HTTP_200_OK,
        )

    except DatabaseError:
        logger.exception("Database health check failed")

        return Response(
            {
                "status": "unhealthy",
                "service": "TruckSafe API",
                "database": "disconnected",
                "timestamp": timezone.now().isoformat(),
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
