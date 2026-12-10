import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.recommendations import router
from app.main import app as main_app


class RecommendationRouteTests(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")
        self.client = TestClient(app)

    def test_recommendations_endpoint_requires_authentication(self):
        response = self.client.get("/api/v1/recommendations")

        self.assertEqual(response.status_code, 401)

    def test_main_openapi_registers_authenticated_endpoint_without_user_params(self):
        operation = main_app.openapi()["paths"][
            "/api/v1/recommendations"
        ]["get"]

        self.assertFalse(operation.get("parameters", []))
        self.assertTrue(operation.get("security"))


if __name__ == "__main__":
    unittest.main()
