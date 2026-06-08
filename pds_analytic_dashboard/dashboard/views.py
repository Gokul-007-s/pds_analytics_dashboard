"""
Dashboard Views.
Renders the main dashboardpages and handles AJAX filter updates.
"""

import logging
import json
from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_http_methods

from data_processing.eda import (
    get_processed_data, get_state_summary, get_district_summary,
    get_time_series, get_top_bottom_states, get_efficiency_breakdown
)
from data_processing.correlation import compute_correlation_matrix, get_scatter_data
from data_processing.inefficiency import generate_insights, detect_inefficient_regions
from dashboard.charts import generate_all_charts, generate_scatter_plot, generate_correlation_heatmap
from dashboard.reports import generate_text_report

logger = logging.getLogger(__name__)


def _get_filter_options(df):
    """
    Extracts unique states, districts, and years from the dataset for filter dropdowns.

    Args:
        df: Processed DataFrame.

    Returns:
        dict: {'states': [...], 'districts': [...], 'years': [...]}
    """
    options = {'states': [], 'districts': [], 'years': []}
    if df.empty:
        return options

    if 'state' in df.columns:
        options['states'] = sorted(df['state'].dropna().unique().tolist())
    if 'district' in df.columns:
        options['districts'] = sorted(df['district'].dropna().unique().tolist())
    if 'year' in df.columns:
        options['years'] = sorted(df['year'].dropna().astype(int).unique().tolist())

    return options


def _apply_filters(df, state_filter=None, district_filter=None, year_filter=None):
    """
    Applies state, district, and year filters to a DataFrame.

    Args:
        df: Processed DataFrame.
        state_filter (str, optional): State name.
        district_filter (str, optional): District name.
        year_filter (int, optional): Year.

    Returns:
        pd.DataFrame: Filtered DataFrame.
    """
    filtered = df.copy()
    if state_filter and 'state' in filtered.columns:
        filtered = filtered[filtered['state'] == state_filter]
    if district_filter and 'district' in filtered.columns:
        filtered = filtered[filtered['district'] == district_filter]
    if year_filter and 'year' in filtered.columns:
        filtered = filtered[filtered['year'] == int(year_filter)]
    return filtered


def dashboard_home(request):
    """
    Main dashboard view.
    Renders the full dashboard with charts, filters, and insights.
    """
    # Get filters from request
    state_filter = request.GET.get('state', '')
    district_filter = request.GET.get('district', '')
    year_filter = request.GET.get('year', '')

    # Fetch data
    df = get_processed_data()
    data_available = not df.empty

    # Filter options for dropdowns
    filter_options = _get_filter_options(df)

    charts = {}
    insights = {}
    state_summary_data = []
    top_states = []
    bottom_states = []
    category_counts = {}

    if data_available:
        # Apply filters to data for charts
        filtered_df = _apply_filters(
            df,
            state_filter or None,
            district_filter or None,
            int(year_filter) if year_filter else None
        )

        # If filtered_df is empty, fall back to full df for charts
        chart_df = filtered_df if not filtered_df.empty else df

        # Correlation matrix
        corr_matrix = compute_correlation_matrix(df)

        # Scatter data
        scatter_data = get_scatter_data(df, 'population', 'allocated')

        # Generate all charts
        charts = generate_all_charts(
            chart_df,
            corr_matrix=corr_matrix,
            scatter_data=scatter_data,
            state_filter=state_filter or None,
            year_filter=int(year_filter) if year_filter else None
        )

        # Insights
        insights = generate_insights(chart_df)
        if isinstance(insights, dict) and 'most_inefficient_df' in insights:
            del insights['most_inefficient_df']

        # State summary table (top 10)
        summary_df = get_state_summary(df)
        if not summary_df.empty:
            state_summary_data = summary_df.head(10).to_dict(orient='records')

        # Top/bottom states
        tb = get_top_bottom_states(df, 'distribution_efficiency', 5)
        if not tb['top'].empty:
            top_states = tb['top'].to_dict(orient='records')
        if not tb['bottom'].empty:
            bottom_states = tb['bottom'].to_dict(orient='records')

        # Category counts
        category_counts = get_efficiency_breakdown(df)

    context = {
        'data_available': data_available,
        'charts': charts,
        'insights': insights,
        'filter_options': filter_options,
        'selected_state': state_filter,
        'selected_district': district_filter,
        'selected_year': year_filter,
        'state_summary': state_summary_data,
        'top_states': top_states,
        'bottom_states': bottom_states,
        'category_counts': category_counts,
        'page_title': 'PDS Analysis Dashboard',
    }

    return render(request, 'dashboard/index.html', context)


def eda_view(request):
    """
    Renders the EDA (Exploratory Data Analysis) page with detailed statistics.
    """
    state_filter = request.GET.get('state', '')
    year_filter = request.GET.get('year', '')

    df = get_processed_data()
    data_available = not df.empty
    filter_options = _get_filter_options(df)

    state_summary = []
    district_summary = []
    time_series_data = []
    outlier_notice = []

    if data_available:
        filtered = _apply_filters(df, state_filter or None, None,
                                   int(year_filter) if year_filter else None)
        work_df = filtered if not filtered.empty else df

        st_sum = get_state_summary(work_df)
        if not st_sum.empty:
            state_summary = st_sum.to_dict(orient='records')

        if state_filter:
            dist_sum = get_district_summary(work_df, state_filter)
            if not dist_sum.empty:
                district_summary = dist_sum.to_dict(orient='records')

        ts = get_time_series(work_df, state_filter or None)
        if not ts.empty:
            time_series_data = ts.to_dict(orient='records')

        # Outlier notice
        from data_processing.eda import detect_outliers_iqr
        for col in ['distribution_efficiency', 'per_capita_distribution']:
            if col in df.columns:
                out = detect_outliers_iqr(df, col)
                if not out.empty:
                    outlier_notice.append({
                        'column': col.replace('_', ' ').title(),
                        'count': len(out)
                    })

    context = {
        'data_available': data_available,
        'filter_options': filter_options,
        'selected_state': state_filter,
        'selected_year': year_filter,
        'state_summary': state_summary,
        'district_summary': district_summary,
        'time_series': time_series_data,
        'outliers': outlier_notice,
        'page_title': 'Exploratory Data Analysis',
    }
    return render(request, 'dashboard/eda.html', context)


def correlation_view(request):
    """
    Renders the Correlation Analysis page.
    """
    df = get_processed_data()
    data_available = not df.empty

    corr_chart = None
    scatter_charts = {}
    key_correlations = []

    if data_available:
        corr_matrix = compute_correlation_matrix(df)
        if not corr_matrix.empty:
            corr_chart = generate_correlation_heatmap(corr_matrix)

        from data_processing.correlation import get_key_correlations
        key_correlations = get_key_correlations(df)

        # Multiple scatter plots
        pairs = [
            ('population', 'allocated'),
            ('poverty_rate', 'distributed'),
            ('distribution_efficiency', 'per_capita_distribution'),
        ]
        for x_col, y_col in pairs:
            scatter_data = get_scatter_data(df, x_col, y_col)
            chart_url = generate_scatter_plot(scatter_data)
            if chart_url:
                scatter_charts[f"{x_col}_vs_{y_col}"] = {
                    'url': chart_url,
                    'title': f"{x_col.replace('_', ' ').title()} vs {y_col.replace('_', ' ').title()}"
                }

    context = {
        'data_available': data_available,
        'corr_chart': corr_chart,
        'scatter_charts': scatter_charts,
        'key_correlations': key_correlations,
        'page_title': 'Correlation Analysis',
    }
    return render(request, 'dashboard/correlation.html', context)


def inefficiency_view(request):
    """
    Renders the Inefficiency Detection page.
    """
    df = get_processed_data()
    data_available = not df.empty
    filter_options = _get_filter_options(df)

    inefficient_regions = []
    inequality_regions = []
    category_summary = {}

    if data_available:
        from data_processing.inefficiency import (
            detect_inefficient_regions, detect_inequality_regions, get_regional_summary
        )
        ineff = detect_inefficient_regions(df, top_n=15)
        if not ineff.empty:
            inefficient_regions = ineff.to_dict(orient='records')

        ineq = detect_inequality_regions(df)
        if not ineq.empty:
            inequality_regions = ineq.head(15).to_dict(orient='records')

        category_summary = get_regional_summary(df)

    context = {
        'data_available': data_available,
        'filter_options': filter_options,
        'inefficient_regions': inefficient_regions,
        'inequality_regions': inequality_regions,
        'category_summary': category_summary,
        'page_title': 'Inefficiency Detection',
    }
    return render(request, 'dashboard/inefficiency.html', context)


def report_view(request):
    """
    Renders the Report page with full text analysis.
    """
    state_filter = request.GET.get('state', '')
    year_filter = request.GET.get('year', '')

    df = get_processed_data()
    filter_options = _get_filter_options(df)

    report_text = generate_text_report(
        state_filter=state_filter or None,
        year_filter=int(year_filter) if year_filter else None
    )

    context = {
        'data_available': not df.empty,
        'filter_options': filter_options,
        'selected_state': state_filter,
        'selected_year': year_filter,
        'report_text': report_text,
        'page_title': 'Analysis Report',
    }
    return render(request, 'dashboard/report.html', context)


def download_report(request):
    """
    Returns the text report as a downloadable .txt file.
    """
    state_filter = request.GET.get('state', '')
    year_filter = request.GET.get('year', '')

    report_text = generate_text_report(
        state_filter=state_filter or None,
        year_filter=int(year_filter) if year_filter else None
    )

    response = HttpResponse(report_text, content_type='text/plain')
    response['Content-Disposition'] = 'attachment; filename="pds_analysis_report.txt"'
    return response


def setup_view(request):
    """
    Renders the data pipeline setup page (ingest + preprocess).
    """
    from data_processing.mongo_client import test_connection
    from data_processing.ingestion import fetch_from_mongo

    mongo_status = test_connection()
    filter_options = {'states': [], 'districts': [], 'years': []}

    counts = {}
    if mongo_status['status'] == 'ok':
        try:
            for col in ['pds_raw', 'fci_raw', 'census_raw', 'merged_data']:
                data = fetch_from_mongo(col)
                counts[col] = len(data)
        except Exception:
            pass

    context = {
        'mongo_status': mongo_status,
        'collection_counts': counts,
        'filter_options': filter_options,
        'page_title': 'Data Pipeline Setup',
    }
    return render(request, 'dashboard/setup.html', context)
