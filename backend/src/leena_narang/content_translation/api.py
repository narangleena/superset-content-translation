from flask import Response, request
from flask_appbuilder.api import expose, protect, safe
from superset.daos.chart import ChartDAO
from superset.daos.dashboard import DashboardDAO
from superset_core.rest_api.api import RestApi
from superset_core.rest_api.decorators import api

from .content_types import field_for, source_text_for
from .service import translate_with_cache
from .translation_store import extension_scope, get_shared_store

# Each DAO's find_by_id applies Superset's access filters, so a user can only
# translate text on assets they are allowed to see.
_DAOS = {
    "dashboard_title": DashboardDAO,
    "chart_title": ChartDAO,
}


@api(
    id="content_translation_api",
    name="Content Translation API",
    description="Translate dashboard and chart titles and cache the results",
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
        """Translate a dashboard or chart title (cached)
        ---
        post:
          description: Translate a dashboard or chart title to the given locale
          requestBody:
            required: true
            content:
              application/json:
                schema:
                  type: object
                  properties:
                    content_type:
                      type: string
                      enum: [dashboard_title, chart_title]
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
              description: Asset not found or not accessible
            422:
              description: Could not translate safely
        """
        body = request.get_json(silent=True) or {}
        content_type = body.get("content_type")
        content_id = body.get("content_id")
        locale = body.get("locale", "fr")
        if (
            field_for(content_type) is None
            or not isinstance(content_id, int)
            or isinstance(content_id, bool)
        ):
            return self.response_400(
                message=(
                    "Need content_type='dashboard_title' or 'chart_title' "
                    "and an integer content_id"
                )
            )

        asset = _DAOS[content_type].find_by_id(content_id)  # applies access filters
        if asset is None:
            return self.response_404()

        source = source_text_for(content_type, asset)
        with extension_scope():
            text, cached = translate_with_cache(
                get_shared_store(), content_type, asset.id, locale, source
            )

        if text is None:
            return self.response(422, message="Could not translate this text safely")
        return self.response(
            200,
            result={
                "content_type": content_type,
                "content_id": asset.id,
                "locale": locale,
                "source": source,
                "text": text,
                "cached": cached,
            },
        )
