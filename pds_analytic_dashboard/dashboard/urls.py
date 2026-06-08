"""
Dashboard URL configuration.
"""

from django.urls import path
from dashboard import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard_home'),
    path('eda/', views.eda_view, name='eda_view'),
    path('correlation/', views.correlation_view, name='correlation_view'),
    path('inefficiency/', views.inefficiency_view, name='inefficiency_view'),
    path('report/', views.report_view, name='report_view'),
    path('report/download/', views.download_report, name='download_report'),
    path('setup/', views.setup_view, name='setup_view'),
]
