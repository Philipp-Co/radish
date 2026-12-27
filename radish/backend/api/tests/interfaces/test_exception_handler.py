from django.test import SimpleTestCase
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from api.domain.errors import Busy, Conflict, DomainError, Forbidden, Invalid, NotFound, ServiceFailed
from api.interfaces.exception_handler import domain_exception_handler


class SpecialConflict(Conflict):
    """Eine Unterklasse erbt den Status ihrer Basis."""


class ExceptionHandlerTests(SimpleTestCase):
    """Fachliche Fehler der domain (api/domain/errors.py) als Antwort."""

    def handle(self, exc: Exception) -> Response:
        response: Response | None = domain_exception_handler(exc, {})
        assert response is not None
        return response

    def test_jede_fehlerart_hat_ihren_status(self) -> None:
        cases: list[tuple[DomainError, int]] = [
            (Invalid("x"), status.HTTP_400_BAD_REQUEST),
            (Forbidden("x"), status.HTTP_403_FORBIDDEN),
            (NotFound("x"), status.HTTP_404_NOT_FOUND),
            (Conflict("x"), status.HTTP_409_CONFLICT),
            (ServiceFailed("x"), status.HTTP_502_BAD_GATEWAY),
            (Busy("x"), status.HTTP_503_SERVICE_UNAVAILABLE),
            (SpecialConflict("x"), status.HTTP_409_CONFLICT),
            (DomainError("x"), status.HTTP_500_INTERNAL_SERVER_ERROR),
        ]
        error: DomainError
        expected: int
        for error, expected in cases:
            with self.subTest(error=type(error).__name__):
                self.assertEqual(self.handle(error).status_code, expected)

    def test_meldung_als_detail(self) -> None:
        self.assertEqual(self.handle(Conflict("Spiel ist bereits voll.")).data, {"detail": "Spiel ist bereits voll."})

    def test_meldung_am_feld(self) -> None:
        self.assertEqual(self.handle(Invalid("vergeben", field="name")).data, {"name": ["vergeben"]})

    def test_andere_fehler_behandelt_drf(self) -> None:
        response: Response = self.handle(ValidationError({"name": ["fehlt"]}))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data, {"name": ["fehlt"]})

    def test_unbekannte_fehler_bleiben_unbehandelt(self) -> None:
        self.assertIsNone(domain_exception_handler(ValueError("kaputt"), {}))
