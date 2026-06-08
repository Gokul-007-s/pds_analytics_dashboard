"""
Data Ingestion Module.
Loads CSV datasets (PDS, FCI, Census) and stores them into MongoDB.
"""

import os
import logging
import pandas as pd
from django.conf import settings
from data_processing.mongo_client import get_collection

logger = logging.getLogger(__name__)

# Collection names in MongoDB
COLLECTION_PDS_RAW = 'pds_raw'
COLLECTION_FCI_RAW = 'fci_raw'
COLLECTION_CENSUS_RAW = 'census_raw'
COLLECTION_MERGED = 'merged_data'


def load_csv(filename):
    """
    Loads a CSV file from the datasets directory.

    Args:
        filename (str): CSV filename (e.g., 'pds_data.csv').

    Returns:
        pd.DataFrame or None: Loaded DataFrame, or None if file not found.
    """
    filepath = os.path.join(settings.DATASETS_DIR, filename)
    if not os.path.exists(filepath):
        logger.warning(f"Dataset file not found: {filepath}")
        return None
    try:
        df = pd.read_csv(filepath)
        logger.info(f"Loaded {filename}: {len(df)} rows, {len(df.columns)} columns.")
        return df
    except Exception as e:
        logger.error(f"Error loading {filename}: {e}")
        return None


def store_to_mongo(df, collection_name, drop_existing=True):
    """
    Stores a DataFrame into a MongoDB collection.

    Args:
        df (pd.DataFrame): DataFrame to store.
        collection_name (str): Target MongoDB collection name.
        drop_existing (bool): Whether to drop existing data before inserting.

    Returns:
        int: Number of records inserted.
    """
    if df is None or df.empty:
        logger.warning(f"No data to store in collection '{collection_name}'.")
        return 0

    try:
        collection = get_collection(collection_name)
        if drop_existing:
            collection.drop()

        # Convert DataFrame to list of dicts
        records = df.to_dict(orient='records')
        # Convert NaN to None for MongoDB compatibility
        cleaned_records = []
        for record in records:
            cleaned = {
                k: (None if (isinstance(v, float) and pd.isna(v)) else v)
                for k, v in record.items()
            }
            cleaned_records.append(cleaned)

        result = collection.insert_many(cleaned_records)
        count = len(result.inserted_ids)
        logger.info(f"Inserted {count} records into '{collection_name}'.")
        return count
    except Exception as e:
        logger.error(f"Error storing data to MongoDB collection '{collection_name}': {e}")
        raise


def ingest_all_datasets():
    """
    Main ingestion function. Loads all three CSV datasets and stores them in MongoDB.

    Returns:
        dict: Summary of records ingested per dataset.
    """
    summary = {}

    # 1. Load and store PDS data
    pds_df = load_csv('pds_data.csv')
    if pds_df is not None:
        count = store_to_mongo(pds_df, COLLECTION_PDS_RAW)
        summary['pds'] = count
    else:
        summary['pds'] = 0

    # 2. Load and store FCI data
    fci_df = load_csv('fci_data.csv')
    if fci_df is not None:
        count = store_to_mongo(fci_df, COLLECTION_FCI_RAW)
        summary['fci'] = count
    else:
        summary['fci'] = 0

    # 3. Load and store Census data
    census_df = load_csv('census_data.csv')
    if census_df is not None:
        count = store_to_mongo(census_df, COLLECTION_CENSUS_RAW)
        summary['census'] = count
    else:
        summary['census'] = 0

    logger.info(f"Ingestion complete. Summary: {summary}")
    return summary


def fetch_from_mongo(collection_name):
    """
    Fetches all documents from a MongoDB collection into a DataFrame.

    Args:
        collection_name (str): MongoDB collection name.

    Returns:
        pd.DataFrame: DataFrame of all documents.
    """
    try:
        collection = get_collection(collection_name)
        data = list(collection.find({}, {'_id': 0}))  # Exclude _id field
        if not data:
            return pd.DataFrame()
        return pd.DataFrame(data)
    except Exception as e:
        logger.error(f"Error fetching from '{collection_name}': {e}")
        return pd.DataFrame()
