"""
URLs for the data_processing app.
Exposes endpoints for ingestion and preprocessing management.
"""

from django.urls import path
from data_processing import views

urlpatterns = [
    path('ingest/', views.ingest_data, name='ingest_data'),
    path('preprocess/', views.preprocess_data, name='preprocess_data'),
    path('status/', views.data_status, name='data_status'),
]
