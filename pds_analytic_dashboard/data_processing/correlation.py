"""
Correlation Analysis Module.
Computes correlations between key variables and prepares data for scatter plots.
"""

import logging
import numpy as np
import pandas as pd
from data_processing.eda import get_processed_data

logger = logging.getLogger(__name__)


def compute_correlation_matrix(df=None, columns=None):
    """
    Computes the correlation matrix for selected numeric columns.

    Args:
        df (pd.DataFrame, optional): Input data. Fetched from DB if None.
        columns (list, optional): Specific columns to include. Defaults to key metrics.

    Returns:
        pd.DataFrame: Correlation matrix.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    default_cols = [
        'population', 'allocated', 'distributed', 'poverty_rate',
        'distribution_efficiency', 'per_capita_distribution',
        'coverage_ratio', 'beneficiaries'
    ]
    cols = columns or [c for c in default_cols if c in df.columns]

    if len(cols) < 2:
        logger.warning("Not enough numeric columns for correlation analysis.")
        return pd.DataFrame()

    corr_matrix = df[cols].corr(method='pearson')
    return corr_matrix.round(4)


def get_scatter_data(df=None, x_col='population', y_col='allocated'):
    """
    Extracts data for a scatter plot between two variables, aggregated by state.

    Args:
        df (pd.DataFrame, optional): Input data.
        x_col (str): Column for the X axis.
        y_col (str): Column for the Y axis.

    Returns:
        dict: {'x': list, 'y': list, 'labels': list, 'x_col': str, 'y_col': str}
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return {'x': [], 'y': [], 'labels': [], 'x_col': x_col, 'y_col': y_col}

    required = [x_col, y_col]
    if not all(c in df.columns for c in required):
        logger.warning(f"Columns {required} not found in data.")
        return {'x': [], 'y': [], 'labels': [], 'x_col': x_col, 'y_col': y_col}

    if 'state' in df.columns:
        agg = df.groupby('state')[[x_col, y_col]].mean().dropna().reset_index()
        return {
            'x': agg[x_col].tolist(),
            'y': agg[y_col].tolist(),
            'labels': agg['state'].tolist(),
            'x_col': x_col,
            'y_col': y_col
        }
    else:
        valid = df[[x_col, y_col]].dropna()
        return {
            'x': valid[x_col].tolist(),
            'y': valid[y_col].tolist(),
            'labels': [],
            'x_col': x_col,
            'y_col': y_col
        }


def get_key_correlations(df=None):
    """
    Extracts the most important pairwise correlations for the insights panel.

    Returns:
        list[dict]: List of {'pair': str, 'correlation': float, 'strength': str}
    """
    if df is None:
        df = get_processed_data()

    corr = compute_correlation_matrix(df)
    if corr.empty:
        return []

    results = []
    pairs_checked = set()

    for col1 in corr.columns:
        for col2 in corr.index:
            if col1 == col2:
                continue
            pair_key = tuple(sorted([col1, col2]))
            if pair_key in pairs_checked:
                continue
            pairs_checked.add(pair_key)

            val = corr.loc[col2, col1]
            if pd.isna(val):
                continue

            abs_val = abs(val)
            if abs_val >= 0.7:
                strength = 'Strong'
            elif abs_val >= 0.4:
                strength = 'Moderate'
            else:
                strength = 'Weak'

            results.append({
                'pair': f"{col1} ↔ {col2}",
                'correlation': round(val, 4),
                'strength': strength,
                'direction': 'Positive' if val >= 0 else 'Negative'
            })

    # Sort by absolute correlation descending
    results.sort(key=lambda x: abs(x['correlation']), reverse=True)
    return results[:10]  # Return top 10 correlations
