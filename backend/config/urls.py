from catalogue.motion_views import authorised_motions, motion_document, synthetic_motion
from catalogue.views import datasets, dictionary_search
from core.api_docs import api_docs, openapi_schema
from core.views import live, ready, services, system_status
from django.urls import include, path

urlpatterns = [
    path("api/studio/", include("studio.urls")),
    path("api/motion/synthetic/", synthetic_motion),
    path("api/motion/assets/", authorised_motions),
    path("api/motion/assets/<int:pk>/", motion_document),
    path("api/health/live/", live),
    path("api/health/ready/", ready),
    path("api/health/services/", services),
    path("api/system/", system_status),
    path("api/openapi.json", openapi_schema),
    path("api/docs/", api_docs),
    path("api/catalogue/datasets/", datasets),
    path("api/catalogue/search/", dictionary_search),
]
