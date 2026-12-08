import os
from datetime import datetime
from dateutil.relativedelta import relativedelta
from pathlib import Path
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
import xarray as xr

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

GEBCO_URL_PATTERN = os.getenv("GEBCO_URL_PATTERN")
GEBCO_YEAR_RECURSION = os.getenv("GEBCO_YEAR_RECURSION")
RAW_OUTPUT_DIRECTORY = os.getenv("RAW_OUTPUT_DIRECTORY")
RAW_OUTPUT_FILENAME_PREFIX = os.getenv("RAW_OUTPUT_FILENAME_PREFIX")
PROCESSED_OUTPUT_DIRECTORY = os.getenv("PROCESSED_OUTPUT_DIRECTORY")
PROCESSED_OUTPUT_FILENAME_PREFIX = os.getenv("PROCESSED_OUTPUT_FILENAME_PREFIX")
GEBCO_RETRIEVED_FILE_NAME_STORE = os.getenv("GEBCO_RETRIEVED_FILE_NAME_STORE")


def write_gebco_filename_to_file(file_containing_name: str, name_to_write: str):
    """
    Have to write a lot of names of files TO files (because they could 
    change year, date, e.t.c between runs...)
    """
    with open(file_containing_name, "w+") as name_store:
        name_store.writelines(name_to_write)


def download_gebco_for_specified_year(year: str,
                                      gebco_url_pattern: str,
                                      downloaded_output_filename_prefix: str,
                                      downloaded_output_directory: str):
    """
    Download GEBCO file for a specified year.
    Construct the URL with string substitution, and retrieve the file with
    streaming/chunk writing, because it's really big.
    """
    download_url = gebco_url_pattern.replace("CURRENTYEAR", str(year))
    download_location = f"{downloaded_output_directory}/{downloaded_output_filename_prefix}_{year}.nc"

    logger.info(f"Preparing to download GEBCO data from {download_url} to "
                f"{download_location}")

    timeout = 30
    retry_count = 3
    try:
        s = requests.Session()
        retries = Retry(
            total=retry_count,
            backoff_factor=0.1,
            allowed_methods={'GET'}
        )
        s.mount(download_url, HTTPAdapter(max_retries=retries))
        #TODO: try 'with requests' and adjust unit tests accordingly?
        response = requests.get(download_url, stream=True, timeout=timeout)
        response.raise_for_status()
        logger.info(f"Downloading GEBCO data from {download_url} to {download_location}")
        with open(download_location, mode="wb") as file:
            for chunk in response.iter_content(chunk_size=5 * 1024):
                if chunk:
                    file.write(chunk)
        logger.info(f"GEBCO data finished saving to: {download_location}")
        return download_location

    except requests.exceptions.ConnectionError as error:
        logger.error(f"Error downloading the GEBCO raw file: {error}")

    except requests.exceptions.HTTPError as error:
        if error.response.status_code == 404:
            logger.error(f"404 error for URL {download_url} - trying earlier year")
            raise
        else:
            logger.error(error.response.__dict__)
            logger.error(f"Error for URL {download_url}")
            raise


def get_years_to_try_downloading(current_year: str, recursion_depth: str):
    """
    Get list of years to try downloading.
    We start with the most recent and work back until we hit the recursion depth.
    """
    years_to_try = []
    years_to_try.append(current_year)

    reference_year = datetime.strptime(str(current_year), "%Y")

    for i in range(1, int(recursion_depth)):
        # deduct the number of years back in time, from the reference year
        # and convert it to a year-only string before putting it in the list
        year = reference_year - relativedelta(years=int(i))
        year = datetime.strftime(year, "%Y")
        years_to_try.append(year)
    return years_to_try


def main():
    """
    Substitute the current year into GEBCO_URL_PATTERN to create this years'
    download link. Download the GEBCO file, with some retry/timeout options
    to give it some leeway.
    In addition, perform logic to:
    - Skip downloading if a processed file already exists
    - If a year's data doesn't exist yet (e.g. very early in a new year), try
     looking for the previous year's file
    """
    #TODO: catch sudden change in case for GEBCO, this changed between 2025 and 2026 for example
    #TODO: try on 404
    current_year = datetime.now().year
    years_to_try = get_years_to_try_downloading(current_year, GEBCO_YEAR_RECURSION)

    success = 0
    for year in years_to_try:
        if success == 0:
            # check a processed GEBCO doesn't already exist
            processed_gebco = f"{PROCESSED_OUTPUT_DIRECTORY}/"\
                f"{PROCESSED_OUTPUT_FILENAME_PREFIX}_{year}.nc"
            if Path(processed_gebco).is_file():
                # assume valid because it's in a 'final' location which should be controlled
                logger.info(f"A processed GEBCO file for year {year} exists "
                            f"at {processed_gebco}")
                write_gebco_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE, processed_gebco)
                success += 1
            else:
                try:
                    output_location = download_gebco_for_specified_year(
                        str(year), 
                        GEBCO_URL_PATTERN,
                        RAW_OUTPUT_FILENAME_PREFIX,
                        RAW_OUTPUT_DIRECTORY,
                        )
                    # store GEBCO file name somewhere that later workflow steps can access
                    write_gebco_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE, output_location)
                    success += 1
                except requests.exceptions.HTTPError as error:
                    logger.error(error)
                    url_for_logs = GEBCO_URL_PATTERN.replace("CURRENTYEAR", str(year))
                    logger.error(f"Error when downloading from {url_for_logs} - trying earlier year")
                    continue
        else:
            # stop once you've successfully downloaded a GEBCO file
            break

if __name__ == "__main__":
    main()