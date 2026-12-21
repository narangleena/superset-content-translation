from flask import Response, request
from flask_appbuilder.api import expose, protect, safe
from superset.daos.dashboard import DashboardDAO
from superset_core.rest_api.api import RestApi
from superset_core.rest_api.decorators import api

from .service import translate_with_cache
from .translation_store import extension_scope, get_shared_store


@api(
    id="content_translation_api",
    name="Content Translation API",
    description="Translate dashboard titles and cache the results",
)
class ContentTranslationAPI(RestApi):
    openapi_spec_tag = "Content Translation"
    class_permission_name = "content_translation"

    @expose("/ping", methods=("GET",))
    @protect()
    @safe
    def ping(self) -> Response:
        """Health check for the Content Translation extension
        ---
        get:
          description: Returns ok if the extension backend is running
          responses:
            200:
              description: Extension is alive
        """
        return self.response(200, result={"status": "ok"})

    @expose("/translate", methods=("POST",))
    @protect()
    @safe
    def translate(self) -> Response:
        """Translate a dashboard title (cached)
        ---
        post:
          description: Translate a dashboard title to the given locale
          requestBody:
            required: true
            content:
              application/json:
                schema:
                  type: object
                  properties:
                    content_type:
                      type: string
                    content_id:
                      type: integer
                    locale:
                      type: string
          responses:
            200:
              description: Translation result
            400:
              description: Bad request
            404:
              description: Dashboard not found or not accessible
            422:
              description: Could not translate safely
        """
        body = request.get_json(silent=True) or {}
        content_type = body.get("content_type")
        content_id = body.get("content_id")
        locale = body.get("locale", "fr")
        if content_type != "dashboard_title" or not isinstance(content_id, int):
            return self.response_400(
                message="Need content_type='dashboard_title' and integer content_id"
            )

        dashboard = DashboardDAO.find_by_id(content_id)  # applies access filters
        if dashboard is None:
            return self.response_404()

        source = dashboard.dashboard_title or ""
        with extension_scope():
            text, cached = translate_with_cache(
                get_shared_store(), content_type, dashboard.id, locale, source
            )

        if text is None:
            return self.response(422, message="Could not translate this text safely")
        return self.response(
            200,
            result={
                "content_type": content_type,
                "content_id": dashboard.id,
                "locale": locale,
                "source": source,
                "text": text,
                "cached": cached,
            },
        )
