"""
Inefficiency Detection Module.
Applies rule-based logic to flag inefficient regions and inequalities.
"""

import logging
import numpy as np
import pandas as pd
from data_processing.eda import get_processed_data

logger = logging.getLogger(__name__)

# ─── Thresholds for classification ───────────────────────────────────────────
EFFICIENCY_THRESHOLD_HIGH = 0.85   # >= 85% → Efficient
EFFICIENCY_THRESHOLD_LOW = 0.65    # < 65% → Critical
POVERTY_THRESHOLD = 30.0           # Poverty rate > 30% is high


def classify_regions(df=None):
    """
    Applies rule-based classification to each row in the dataset.
    Updates / confirms the 'efficiency_category' column.

    Categories:
        - Efficient:      efficiency >= 85%
        - Underperforming: 65% <= efficiency < 85%
        - Critical:       efficiency < 65%, or high poverty + low distribution

    Args:
        df (pd.DataFrame, optional): Input processed data.

    Returns:
        pd.DataFrame: Data with 'efficiency_category' column updated.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    df = df.copy()

    def _classify(row):
        eff = row.get('distribution_efficiency', np.nan)
        pov = row.get('poverty_rate', 0.0)

        if pd.isna(eff):
            return 'Unknown'
        if eff >= EFFICIENCY_THRESHOLD_HIGH:
            return 'Efficient'
        elif eff >= EFFICIENCY_THRESHOLD_LOW:
            # Moderate efficiency — check poverty
            if pov > POVERTY_THRESHOLD:
                return 'Critical'
            return 'Underperforming'
        else:
            return 'Critical'

    df['efficiency_category'] = df.apply(_classify, axis=1)
    return df


def detect_inefficient_regions(df=None, top_n=10):
    """
    Returns the most inefficient regions (state + district) sorted by efficiency.

    Args:
        df (pd.DataFrame, optional): Input data.
        top_n (int): Number of worst-performing regions to return.

    Returns:
        pd.DataFrame: Sorted list of most inefficient regions.
    """
    if df is None:
        df = get_processed_data()
    if df.empty or 'distribution_efficiency' not in df.columns:
        return pd.DataFrame()

    cols = [c for c in ['state', 'district', 'year', 'distribution_efficiency',
                         'poverty_rate', 'efficiency_category'] if c in df.columns]
    result = df[cols].dropna(subset=['distribution_efficiency'])
    result = result.sort_values('distribution_efficiency', ascending=True)
    return result.head(top_n)


def detect_inequality_regions(df=None):
    """
    Identifies regions with high poverty but low allocation/distribution.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        pd.DataFrame: Inequality-flagged regions.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return pd.DataFrame()

    if 'inequality_flag' in df.columns:
        flagged = df[df['inequality_flag'] == True]
    elif 'poverty_rate' in df.columns and 'per_capita_distribution' in df.columns:
        median_dist = df['per_capita_distribution'].median()
        flagged = df[
            (df['poverty_rate'] > POVERTY_THRESHOLD) &
            (df['per_capita_distribution'] < median_dist)
        ]
    else:
        return pd.DataFrame()

    cols = [c for c in ['state', 'district', 'year', 'poverty_rate',
                         'per_capita_distribution', 'allocated',
                         'distribution_efficiency'] if c in df.columns]
    return flagged[cols].sort_values('poverty_rate', ascending=False)


def get_regional_summary(df=None):
    """
    Returns a summary count of each efficiency category across all regions.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        dict: {'Efficient': int, 'Underperforming': int, 'Critical': int, 'Unknown': int}
    """
    if df is None:
        df = get_processed_data()
    classified = classify_regions(df)
    if classified.empty or 'efficiency_category' not in classified.columns:
        return {}

    counts = classified['efficiency_category'].value_counts().to_dict()
    return counts


def generate_insights(df=None):
    """
    Generates key textual insights from the analysis.

    Args:
        df (pd.DataFrame, optional): Input data.

    Returns:
        dict: Dictionary containing insight strings and DataFrames.
    """
    if df is None:
        df = get_processed_data()
    if df.empty:
        return {
            'error': 'No data available. Please run data ingestion and preprocessing first.'
        }

    classified = classify_regions(df)
    insights = {}

    # 1. Overall efficiency stats
    if 'distribution_efficiency' in classified.columns:
        avg_eff = classified['distribution_efficiency'].mean()
        insights['avg_efficiency'] = round(avg_eff * 100, 2)
        insights['avg_efficiency_label'] = (
            'Good' if avg_eff >= 0.80 else
            'Moderate' if avg_eff >= 0.65 else 'Poor'
        )

    # 2. Regional category breakdown
    insights['category_counts'] = get_regional_summary(classified)

    # 3. Most inefficient states
    inefficient = detect_inefficient_regions(classified, top_n=5)
    if not inefficient.empty and 'state' in inefficient.columns:
        insights['most_inefficient'] = inefficient['state'].unique().tolist()[:5]
        insights['most_inefficient_df'] = inefficient
    else:
        insights['most_inefficient'] = []

    # 4. Best performing states
    if 'distribution_efficiency' in classified.columns and 'state' in classified.columns:
        state_eff = classified.groupby('state')['distribution_efficiency'].mean()
        top_states = state_eff.nlargest(5).reset_index()
        insights['best_performing'] = top_states['state'].tolist()
        insights['best_eff_values'] = top_states['distribution_efficiency'].round(4).tolist()
    else:
        insights['best_performing'] = []
        insights['best_eff_values'] = []

    # 5. Inequality regions
    inequality = detect_inequality_regions(classified)
    if not inequality.empty and 'state' in inequality.columns:
        insights['inequality_states'] = inequality['state'].unique().tolist()[:5]
    else:
        insights['inequality_states'] = []

    # 6. Time trends (if year column exists)
    if 'year' in classified.columns and 'distribution_efficiency' in classified.columns:
        trend = classified.groupby('year')['distribution_efficiency'].mean()
        years = trend.index.tolist()
        values = trend.values.tolist()
        if len(years) >= 2:
            direction = 'improving' if values[-1] > values[0] else 'declining'
            insights['trend_direction'] = direction
            insights['trend_years'] = years
            insights['trend_values'] = [round(v, 4) for v in values]
        else:
            insights['trend_direction'] = 'stable'

    return insights
