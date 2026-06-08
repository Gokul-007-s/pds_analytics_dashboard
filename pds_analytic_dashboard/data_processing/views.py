"""
Views for the data_processing app.
Handles data ingestion and preprocessing requests.
"""

import json
import logging
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.shortcuts import render

from data_processing.ingestion import ingest_all_datasets, fetch_from_mongo
from data_processing.preprocessing import run_full_preprocessing
from data_processing.mongo_client import test_connection

logger = logging.getLogger(__name__)


@require_http_methods(["GET", "POST"])
def ingest_data(request):
    """
    Triggers data ingestion from CSV files into MongoDB.
    GET: Returns current ingestion status.
    POST: Runs the ingestion pipeline.
    """
    if request.method == 'POST':
        try:
            summary = ingest_all_datasets()
            return JsonResponse({
                'status': 'success',
                'message': 'Data ingestion completed successfully.',
                'records_ingested': summary
            })
        except Exception as e:
            logger.error(f"Ingestion error: {e}")
            return JsonResponse({
                'status': 'error',
                'message': str(e)
            }, status=500)

    # GET: just status
    try:
        pds_count = len(list(fetch_from_mongo('pds_raw').index))
        fci_count = len(list(fetch_from_mongo('fci_raw').index))
        census_count = len(list(fetch_from_mongo('census_raw').index))
        return JsonResponse({
            'status': 'ok',
            'pds_records': pds_count,
            'fci_records': fci_count,
            'census_records': census_count,
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


@require_http_methods(["GET", "POST"])
def preprocess_data(request):
    """
    Triggers the full preprocessing pipeline.
    """
    if request.method == 'POST':
        try:
            df = run_full_preprocessing()
            return JsonResponse({
                'status': 'success',
                'message': 'Preprocessing completed.',
                'rows': len(df),
                'columns': list(df.columns)
            })
        except Exception as e:
            logger.error(f"Preprocessing error: {e}")
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

    # GET
    try:
        df = fetch_from_mongo('merged_data')
        return JsonResponse({
            'status': 'ok',
            'merged_records': len(df),
            'columns': list(df.columns) if not df.empty else []
        })
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)


def data_status(request):
    """
    Returns the overall data pipeline status including MongoDB connection.
    """
    mongo_status = test_connection()

    pds_count, fci_count, census_count, merged_count = 0, 0, 0, 0
    if mongo_status['status'] == 'ok':
        try:
            pds_count = len(fetch_from_mongo('pds_raw'))
            fci_count = len(fetch_from_mongo('fci_raw'))
            census_count = len(fetch_from_mongo('census_raw'))
            merged_count = len(fetch_from_mongo('merged_data'))
        except Exception:
            pass

    return JsonResponse({
        'mongodb': mongo_status,
        'collections': {
            'pds_raw': pds_count,
            'fci_raw': fci_count,
            'census_raw': census_count,
            'merged_data': merged_count,
        }
    })
