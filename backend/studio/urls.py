from django.urls import path

from . import views
from .capture import views as capture
from .signing import views as signing
from .translation import views as translation

urlpatterns = [
    path("lectures/<uuid:lecture_id>/signing-tracks/", signing.tracks),
    path("signing-tracks/<uuid:pk>/", signing.detail),
    path("signing-tracks/<uuid:pk>/alignment/", signing.alignment),
    path("signing-tracks/<uuid:pk>/review/", signing.review),
    path("signing-tracks/<uuid:pk>/render/", signing.render),
    path("signing-tracks/<uuid:pk>/video/", signing.video),
    path("translation/status/", translation.status),
    path("translation/schema/", translation.schema),
    path("translation/drafts/", translation.drafts),
    path("translation/drafts/<uuid:pk>/", translation.detail),
    path("translation/drafts/<uuid:pk>/export/<str:kind>/", translation.export),
    path("translation/drafts/<uuid:pk>/mapping/", translation.mapping),
    path("translation/dictionary/", translation.lookup),
    path("capture/", capture.sessions),
    path("capture/<uuid:pk>/", capture.detail),
    path("capture/<uuid:pk>/cancel/", capture.cancel),
    path("capture/<uuid:pk>/files/<str:kind>/", capture.file),
    path("session/", views.session),
    path("login/", views.sign_in),
    path("logout/", views.sign_out),
    path("overview/", views.overview),
    path("avatars/<int:pk>/file/", views.avatar_file),
    path("lectures/upload/", views.upload),
    path("lectures/<uuid:pk>/", views.lecture_detail),
    path("lectures/<uuid:pk>/video/", views.lecture_video),
    path("renders/", views.start_render),
    path("renders/<uuid:pk>/control/", views.render_control),
    path("renders/<uuid:pk>/<str:kind>/", views.render_file),
    path("research/", views.research_drafts),
    path("research/<uuid:pk>/", views.review_draft),
]
