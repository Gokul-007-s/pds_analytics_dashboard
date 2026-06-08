"""
Exploratory Data Analysis (EDA) Module.
Generates statistical summaries, detects outliers, and provides trend data.
"""

import logging
import numpy as np
import pandas as pd
from data_processing.ingestion import fetch_from_mongo

logger = logging.getLogger(__name__)


def get_processed_data():
    """
    Fetches the merged and processed dataset from MongoDB.

    Returns:
        pd.DataFrame: Processed data, or empty DataFrame if unavailable.
    """
    df = fetch_from_mongo('merged_data')
    if df.empty:
        logger.warning("No processed data found. Run preprocessing first.")
    return df


def get_state_summary(df=None):
    """
    Generates a state-wise summary of key metrics.

    Args:
        df (pd.DataFrame, optional): Input data. Fetches from DB if None.

    Returns:
        pd.DataFrame: State-level aggregated metrics.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    numeric_cols = [c for c in ['allocated', 'distributed', 'beneficiaries',
                                 'population', 'distribution_efficiency',
                                 'per_capita_distribution', 'coverage_ratio',
                                 'poverty_rate'] if c in df.columns]

    summary = df.groupby('state')[numeric_cols].mean().reset_index()
    summary = summary.round(4)
    return summary


def get_district_summary(df=None, state=None):
    """
    Generates a district-wise summary, optionally filtered by state.

    Args:
        df (pd.DataFrame, optional): Input data.
        state (str, optional): Filter by this state.

    Returns:
        pd.DataFrame: District-level aggregated metrics.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    if state and 'state' in df.columns:
        df = df[df['state'] == state]

    if 'district' not in df.columns:
        return pd.DataFrame()

    numeric_cols = [c for c in ['allocated', 'distributed', 'beneficiaries',
                                 'distribution_efficiency', 'per_capita_distribution',
                                 'coverage_ratio'] if c in df.columns]
    summary = df.groupby(['state', 'district'])[numeric_cols].mean().reset_index()
    return summary.round(4)


def get_time_series(df=None, state=None):
    """
    Generates a year-wise time-series of key metrics.

    Args:
        df (pd.DataFrame, optional): Input data.
        state (str, optional): Filter by this state.

    Returns:
        pd.DataFrame: Year-level aggregated metrics.
    """
    if df is None:
        df = get_processed_data()
    if df.empty or 'year' not in df.columns:
        return pd.DataFrame()

    if state and 'state' in df.columns:
        df = df[df['state'] == state]

    numeric_cols = [c for c in ['allocated', 'distributed', 'distribution_efficiency',
                                 'per_capita_distribution', 'coverage_ratio'] if c in df.columns]
    ts = df.groupby('year')[numeric_cols].mean().reset_index()
    ts = ts.sort_values('year')
    return ts.round(4)


def detect_outliers_iqr(df, column):
    """
    Detects outliers in a column using the IQR method.

    Args:
        df (pd.DataFrame): Input data.
        column (str): Column name to check for outliers.

    Returns:
        pd.DataFrame: Rows considered outliers.
    """
    if column not in df.columns:
        return pd.DataFrame()

    Q1 = df[column].quantile(0.25)
    Q3 = df[column].quantile(0.75)
    IQR = Q3 - Q1
    lower = Q1 - 1.5 * IQR
    upper = Q3 + 1.5 * IQR
    outliers = df[(df[column] < lower) | (df[column] > upper)]
    return outliers


def get_outlier_summary(df=None):
    """
    Returns a summary of outliers in distribution efficiency and per capita distribution.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        dict: Outlier DataFrames keyed by column name.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return {}

    result = {}
    for col in ['distribution_efficiency', 'per_capita_distribution', 'coverage_ratio']:
        if col in df.columns:
            outliers = detect_outliers_iqr(df, col)
            result[col] = outliers

    return result


def get_efficiency_breakdown(df=None):
    """
    Returns a count of regions per efficiency category.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        dict: {category: count}
    """
    if df is None:
        df = get_processed_data()
    if df.empty or 'efficiency_category' not in df.columns:
        return {}

    counts = df['efficiency_category'].value_counts().to_dict()
    return counts


def get_top_bottom_states(df=None, metric='distribution_efficiency', n=5):
    """
    Returns the top-n and bottom-n states by a given metric.

    Args:
        df (pd.DataFrame, optional): Input data.
        metric (str): Metric column to rank by.
        n (int): Number of states for top/bottom.

    Returns:
        dict: {'top': DataFrame, 'bottom': DataFrame}
    """
    if df is None:
        df = get_processed_data()
    if df.empty or metric not in df.columns:
        return {'top': pd.DataFrame(), 'bottom': pd.DataFrame()}

    state_avg = df.groupby('state')[metric].mean().reset_index()
    state_avg = state_avg.dropna(subset=[metric])
    state_avg = state_avg.sort_values(metric, ascending=False)

    return {
        'top': state_avg.head(n),
        'bottom': state_avg.tail(n).sort_values(metric)
    }


def get_descriptor_stats(df=None):
    """
    Generates descriptive statistics for the processed dataset.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        pd.DataFrame: Descriptive statistics.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    numeric_df = df.select_dtypes(include=[np.number])
    return numeric_df.describe().round(4)
