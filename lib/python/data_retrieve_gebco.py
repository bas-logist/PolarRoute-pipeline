import os
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from pathlib import Path
import logging
import sys
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

# setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GEBCO_URL_PATTERN = os.getenv("GEBCO_URL_PATTERN")
GEBCO_YEAR_RECURSION = os.getenv("GEBCO_YEAR_RECURSION")
RAW_OUTPUT_FILENAME_PREFIX = os.getenv("RAW_OUTPUT_FILENAME_PREFIX")
PROCESSED_OUTPUT_DIRECTORY = os.getenv("PROCESSED_OUTPUT_DIRECTORY")
PROCESSED_OUTPUT_FILENAME_PREFIX = os.getenv("PROCESSED_OUTPUT_FILENAME_PREFIX")
RAW_OUTPUT_DIRECTORY = os.getenv("RAW_OUTPUT_DIRECTORY")


def download_gebco_for_specified_year(year: str,
                                      gebco_url_pattern: str,
                                      downloaded_output_filename_prefix: str,
                                      downloaded_output_directory: str,
                                      processed_output_filename_prefix: str,
                                      processed_output_directory: str):
    """
    Download GEBCO file for a specified year, if it doesn't already exist.
    Construct the URL with string substitution, and retrieve the file with
    streaming/chunk writing, because it's really big.
    """
    processed_gebco = f"{processed_output_directory}/"\
        f"{processed_output_filename_prefix}_{year}.nc"
    if Path(processed_gebco).is_file():
        logger.info(f"A processed GEBCO file for year {year} exists "
                    f"at {processed_gebco} - skipping download")
        sys.exit()
    
    download_url = gebco_url_pattern.replace("CURRENTYEAR", str(year))
    downloaded_output_filename=f"{downloaded_output_filename_prefix}_{year}.nc"
    logger.info(f"Preparing to download GEBCO data from {download_url} to"
                f" {downloaded_output_directory}/{downloaded_output_filename}")

    timeout = 20
    retries = 3
    try:
        s = requests.Session()
        retries = Retry(
            total=retries,
            backoff_factor=0.1,
            allowed_methods={'GET'}
        )
        s.mount('https://', HTTPAdapter(max_retries=retries))
        response = requests.get(download_url, stream=True, timeout=timeout,
                                retries=retries)
        response.raise_for_status()
        logger.info(f"Downloaded GEBCO data from {download_url} to "
        f"{downloaded_output_directory}/{downloaded_output_filename}")
        with open(f"{downloaded_output_directory}/{downloaded_output_filename}", mode="w+") as file:
            for chunk in response.iter_content(chunk_size=10 * 1024):
                file.write(chunk)
        logger.info(f"GEBCO data finished saving to: {downloaded_output_directory}/{downloaded_output_filename}")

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
    In the event of a 404, try looking for the previous year's file, in case
    this year's forecast isn't out yet.
    """
    current_year = datetime.now().year
    years_to_try = get_years_to_try_downloading(current_year, GEBCO_YEAR_RECURSION)

    success = 0
    for year in years_to_try:
        if success == 0:
            try:
                download_gebco_for_specified_year(
                    str(year), 
                    GEBCO_URL_PATTERN,
                    RAW_OUTPUT_FILENAME_PREFIX,
                    RAW_OUTPUT_DIRECTORY,
                    PROCESSED_OUTPUT_FILENAME_PREFIX,
                    PROCESSED_OUTPUT_DIRECTORY,
                    GEBCO_YEAR_RECURSION
                    )
                success += 1
            except requests.exceptions.HTTPError as error:
                logger.error(error)
                logger.error(f"Error when downloading from {GEBCO_URL_PATTERN} for {year} - trying earlier year")
                continue
        else:
            # stop once you've successfully downloaded a GEBCO file
            break

if __name__ == "__main__":
    main()