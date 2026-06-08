"""
Data Preprocessing Module.
Cleans, normalizes, merges datasets, and engineers new features.
"""

import logging
import numpy as np
import pandas as pd
from data_processing.ingestion import (
    fetch_from_mongo, store_to_mongo,
    COLLECTION_PDS_RAW, COLLECTION_FCI_RAW, COLLECTION_CENSUS_RAW, COLLECTION_MERGED
)

logger = logging.getLogger(__name__)

# ─── State name standardization map ──────────────────────────────────────────
STATE_NAME_MAP = {
    'andhra pradesh': 'Andhra Pradesh',
    'arunachal pradesh': 'Arunachal Pradesh',
    'assam': 'Assam',
    'bihar': 'Bihar',
    'chhattisgarh': 'Chhattisgarh',
    'goa': 'Goa',
    'gujarat': 'Gujarat',
    'haryana': 'Haryana',
    'himachal pradesh': 'Himachal Pradesh',
    'jharkhand': 'Jharkhand',
    'karnataka': 'Karnataka',
    'kerala': 'Kerala',
    'madhya pradesh': 'Madhya Pradesh',
    'maharashtra': 'Maharashtra',
    'manipur': 'Manipur',
    'meghalaya': 'Meghalaya',
    'mizoram': 'Mizoram',
    'nagaland': 'Nagaland',
    'odisha': 'Odisha',
    'punjab': 'Punjab',
    'rajasthan': 'Rajasthan',
    'sikkim': 'Sikkim',
    'tamil nadu': 'Tamil Nadu',
    'telangana': 'Telangana',
    'tripura': 'Tripura',
    'uttar pradesh': 'Uttar Pradesh',
    'uttarakhand': 'Uttarakhand',
    'west bengal': 'West Bengal',
    'delhi': 'Delhi',
    'jammu and kashmir': 'Jammu and Kashmir',
    'ladakh': 'Ladakh',
    'puducherry': 'Puducherry',
}


def standardize_state_name(name):
    """
    Standardizes a state name to a consistent casing format.

    Args:
        name (str): Raw state name.

    Returns:
        str: Standardized state name.
    """
    if pd.isna(name):
        return None
    cleaned = str(name).strip().lower()
    return STATE_NAME_MAP.get(cleaned, str(name).strip().title())


def handle_missing_values(df, numeric_strategy='median', categorical_strategy='unknown'):
    """
    Handles missing values in a DataFrame.

    Args:
        df (pd.DataFrame): Input DataFrame.
        numeric_strategy (str): 'median', 'mean', or 'zero'.
        categorical_strategy (str): Replacement value for categorical NaNs.

    Returns:
        pd.DataFrame: DataFrame with missing values handled.
    """
    df = df.copy()
    for col in df.columns:
        if df[col].dtype in [np.float64, np.int64, float, int]:
            if numeric_strategy == 'median':
                fill_val = df[col].median()
            elif numeric_strategy == 'mean':
                fill_val = df[col].mean()
            else:
                fill_val = 0
            df[col] = df[col].fillna(fill_val)
        else:
            df[col] = df[col].fillna(categorical_strategy)
    return df


def normalize_units(df):
    """
    Normalizes numeric columns by ensuring they are of correct types
    and converting string numbers if needed.

    Args:
        df (pd.DataFrame): Input DataFrame.

    Returns:
        pd.DataFrame: DataFrame with normalized numeric types.
    """
    df = df.copy()
    for col in df.columns:
        if col.lower() not in ['state', 'district', 'region', 'category', 'year']:
            try:
                df[col] = pd.to_numeric(df[col], errors='coerce')
            except Exception:
                pass
    return df


def preprocess_pds(df):
    """
    Preprocesses the PDS dataset:
    - Standardizes state/district names
    - Handles missing values
    - Normalizes numeric units

    Args:
        df (pd.DataFrame): Raw PDS DataFrame.

    Returns:
        pd.DataFrame: Cleaned PDS DataFrame.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    # Standardize state names
    if 'state' in df.columns:
        df['state'] = df['state'].apply(standardize_state_name)
    if 'district' in df.columns:
        df['district'] = df['district'].apply(
            lambda x: str(x).strip().title() if pd.notna(x) else 'Unknown'
        )

    # Normalize numeric columns
    df = normalize_units(df)

    # Handle missing values
    df = handle_missing_values(df)

    return df


def preprocess_fci(df):
    """
    Preprocesses the FCI (Food Corporation of India) dataset.

    Args:
        df (pd.DataFrame): Raw FCI DataFrame.

    Returns:
        pd.DataFrame: Cleaned FCI DataFrame.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    if 'state' in df.columns:
        df['state'] = df['state'].apply(standardize_state_name)

    df = normalize_units(df)
    df = handle_missing_values(df)
    return df


def preprocess_census(df):
    """
    Preprocesses the Census dataset.

    Args:
        df (pd.DataFrame): Raw Census DataFrame.

    Returns:
        pd.DataFrame: Cleaned Census DataFrame.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    df = df.copy()

    if 'state' in df.columns:
        df['state'] = df['state'].apply(standardize_state_name)

    df = normalize_units(df)
    df = handle_missing_values(df)
    return df


def merge_datasets(pds_df, fci_df, census_df):
    """
    Merges PDS, FCI, and Census DataFrames on 'state' and 'year' keys.

    Args:
        pds_df (pd.DataFrame): Preprocessed PDS data.
        fci_df (pd.DataFrame): Preprocessed FCI data.
        census_df (pd.DataFrame): Preprocessed Census data.

    Returns:
        pd.DataFrame: Merged DataFrame.
    """
    if pds_df.empty:
        logger.warning("PDS DataFrame is empty; cannot merge.")
        return pd.DataFrame()

    merge_keys = ['state', 'year']

    # Merge PDS with FCI on state + year if both have those columns
    if not fci_df.empty and all(k in fci_df.columns for k in merge_keys) \
            and all(k in pds_df.columns for k in merge_keys):
        merged = pd.merge(pds_df, fci_df, on=merge_keys, how='left', suffixes=('', '_fci'))
    else:
        merged = pds_df.copy()

    # Merge with Census on state + year
    if not census_df.empty and all(k in census_df.columns for k in merge_keys) \
            and all(k in merged.columns for k in merge_keys):
        merged = pd.merge(merged, census_df, on=merge_keys, how='left', suffixes=('', '_census'))

    logger.info(f"Merged dataset: {len(merged)} rows, {len(merged.columns)} columns.")
    return merged


def engineer_features(df):
    """
    Creates derived features for analysis:
    - distribution_efficiency: distributed / allocated
    - per_capita_distribution: distributed / population
    - coverage_ratio: beneficiaries / population
    - efficiency_category: Efficient / Underperforming / Critical

    Args:
        df (pd.DataFrame): Merged DataFrame.

    Returns:
        pd.DataFrame: DataFrame with new engineered columns.
    """
    df = df.copy()

    # Distribution Efficiency = Distributed / Allocated
    if 'allocated' in df.columns and 'distributed' in df.columns:
        df['distribution_efficiency'] = np.where(
            df['allocated'] > 0,
            df['distributed'] / df['allocated'],
            np.nan
        )
        df['distribution_efficiency'] = df['distribution_efficiency'].clip(0, 1)
    else:
        df['distribution_efficiency'] = np.nan

    # Per Capita Distribution = Distributed / Population
    if 'distributed' in df.columns and 'population' in df.columns:
        df['per_capita_distribution'] = np.where(
            df['population'] > 0,
            df['distributed'] / df['population'],
            np.nan
        )
    else:
        df['per_capita_distribution'] = np.nan

    # Coverage Ratio = Beneficiaries / Population
    if 'beneficiaries' in df.columns and 'population' in df.columns:
        df['coverage_ratio'] = np.where(
            df['population'] > 0,
            df['beneficiaries'] / df['population'],
            np.nan
        )
        df['coverage_ratio'] = df['coverage_ratio'].clip(0, 1)
    else:
        df['coverage_ratio'] = np.nan

    # Efficiency Category (rule-based classification)
    def classify_efficiency(row):
        eff = row.get('distribution_efficiency', np.nan)
        pov = row.get('poverty_rate', 0)

        if pd.isna(eff):
            return 'Unknown'
        if eff >= 0.85:
            return 'Efficient'
        elif eff >= 0.65:
            if pov > 30:
                return 'Critical'
            return 'Underperforming'
        else:
            return 'Critical'

    df['efficiency_category'] = df.apply(classify_efficiency, axis=1)

    # Inequality flag: high poverty + low allocation per capita
    if 'poverty_rate' in df.columns and 'per_capita_distribution' in df.columns:
        median_dist = df['per_capita_distribution'].median()
        df['inequality_flag'] = (
            (df['poverty_rate'] > 30) & (df['per_capita_distribution'] < median_dist)
        )
    else:
        df['inequality_flag'] = False

    logger.info("Feature engineering complete.")
    return df


def run_full_preprocessing():
    """
    Orchestrates the full preprocessing pipeline:
    1. Fetch raw data from MongoDB
    2. Preprocess each dataset
    3. Merge all datasets
    4. Engineer features
    5. Store the merged+processed data back to MongoDB

    Returns:
        pd.DataFrame: The fully processed and merged DataFrame.
    """
    # Fetch raw data from MongoDB
    pds_raw = fetch_from_mongo('pds_raw')
    fci_raw = fetch_from_mongo('fci_raw')
    census_raw = fetch_from_mongo('census_raw')

    # Preprocess
    pds_clean = preprocess_pds(pds_raw)
    fci_clean = preprocess_fci(fci_raw)
    census_clean = preprocess_census(census_raw)

    # Merge
    merged = merge_datasets(pds_clean, fci_clean, census_clean)

    if merged.empty:
        logger.warning("Merged dataset is empty. Cannot proceed.")
        return pd.DataFrame()

    # Engineer features
    final_df = engineer_features(merged)

    # Store processed data back to MongoDB
    store_to_mongo(final_df, 'merged_data', drop_existing=True)

    logger.info(f"Preprocessing pipeline complete. Final dataset: {len(final_df)} rows.")
    return final_df
