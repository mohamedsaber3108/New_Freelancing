from django.urls import path

from .views import HelpArticleDetailView, HelpArticleListView, HomepageMetricsView

urlpatterns = [
    path("help/articles", HelpArticleListView.as_view(), name="help-articles"),
    path("help/articles/<slug:slug>", HelpArticleDetailView.as_view(), name="help-article"),
    path("public/homepage-metrics", HomepageMetricsView.as_view(), name="homepage-metrics"),
]
