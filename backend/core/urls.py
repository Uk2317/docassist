from django.urls import path

from documents import views

urlpatterns = [
    path("api/status", views.status),
    path("api/register", views.register),
    path("api/login", views.login_view),
    path("api/logout", views.logout_view),
    path("api/documents", views.documents),
    path("api/documents/<int:doc_id>", views.document_detail),
    path("api/documents/<int:doc_id>/ask", views.ask),
]
