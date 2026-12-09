import os
from datetime import datetime
from dateutil.relativedelta import relativedelta
import sys
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
import subprocess

from utils.data_retrieval_utils import write_filename_to_file, \
    check_existing_netcdf_file_validity

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

GEBCO_URL_PATTERN = os.environ["GEBCO_URL_PATTERN"]
GEBCO_YEAR_RECURSION = os.environ["GEBCO_YEAR_RECURSION"]
RAW_OUTPUT_DIRECTORY = os.environ["RAW_OUTPUT_DIRECTORY"]
RAW_OUTPUT_FILENAME_PREFIX = os.environ["RAW_OUTPUT_FILENAME_PREFIX"]
PROCESSED_OUTPUT_DIRECTORY = os.environ["PROCESSED_OUTPUT_DIRECTORY"]
PROCESSED_OUTPUT_FILENAME_PREFIX = os.environ["PROCESSED_OUTPUT_FILENAME_PREFIX"]
GEBCO_RETRIEVED_FILE_NAME_STORE = os.environ["GEBCO_RETRIEVED_FILE_NAME_STORE"]


def download_gebco_wget(download_url: str,
                        download_location: str):
    """
    Download GEBCO for a specified year.
    Use wget to get around heavy restrictions.
    """ 
    logger.info(f"Preparing to download GEBCO data from {download_url} to "
                f"{download_location}")

    timeout = 40
    retry_count = 3

    wget_command = ["wget", "-nv", "-nd", "-np", "-nH", f"--tries={retry_count}", 
                    f"--timeout={timeout}",  "-e", "robots=off", "-O", download_location, download_url]

    try:
        # this will run the download and wait (note that Popen doesn't wait, 
        # which causes the pipeline to run ahead and trip over!)
        subprocess.run(wget_command, check=True)
    except subprocess.CalledProcessError as e:
        logger.error(f"Subprocess failed on wget for GEGCO download: {e}")
    
    logger.info(f"GEBCO data finished saving to: {download_location}")
    return download_location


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


def case_swap_last_gebco_only(gebco_url_pattern):
    """
    Sometimes the last 'gebco' in the URL pattern, is a different case.
    E.g.: /my/path/to/gebco/netcdf4/gebco_2026.nc, vs
     /my/path/to/gebco/netcdf4/GEBCO_2026.nc.
    This function swaps the case of just that GEBCO and not the other ones.
    """
    last_bit_url_pattern = gebco_url_pattern.split("/")[-1]
    first_bit_url_pattern = gebco_url_pattern.split("/")[:-1]

    # assumes the last bit of the URL pattern starts with 'GEBCO' or 'gebco'
    changed_bit = last_bit_url_pattern.split("_")[0].swapcase()
    unchanged_bit = last_bit_url_pattern.split("_")[1]

    return f"{first_bit_url_pattern}/{changed_bit}_{unchanged_bit}"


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
    current_year = datetime.now().year
    years_to_try = get_years_to_try_downloading(current_year, GEBCO_YEAR_RECURSION)

    success = 0
    for year in years_to_try:
        if success == 0:
            logger.info(f"Looking at GEBCO files for year {year}")
            # We're only looking at the raw GEBCO at this point. We assume
            # that both raw and processed GEBCO are kept - gives us the chance
            # to add md5sum checks for updates later, if they become available
            raw_gebco_fullpath = f"{RAW_OUTPUT_DIRECTORY}/{RAW_OUTPUT_FILENAME_PREFIX}_{year}.nc"

            valid_raw_gebco_file_exists = check_existing_netcdf_file_validity(
                raw_gebco_fullpath
                )
            if valid_raw_gebco_file_exists:
                # store GEBCO file name somewhere that later workflow steps can access
                write_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE, raw_gebco_fullpath)
                success += 1
            else:
                download_url = GEBCO_URL_PATTERN.replace("CURRENTYEAR", str(year))
                try:
                    output_location = download_gebco_wget(
                        download_url,
                        raw_gebco_fullpath
                        )
                    # store GEBCO file name somewhere that later workflow steps can access
                    write_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE, output_location)
                    success += 1
                except requests.exceptions.HTTPError as error:
                    logger.error(error)
                    logger.error(f"Error when downloading from {download_url} "
                                 "- trying case-swap")
                    try:
                        new_url_pattern = case_swap_last_gebco_only(GEBCO_URL_PATTERN)
                        new_download_url = new_url_pattern.replace("CURRENTYEAR", str(year))
                        output_location = download_gebco_wget(
                                                new_download_url,
                                                raw_gebco_fullpath
                                                )
                        # store GEBCO file name somewhere that later workflow steps can access
                        write_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE, output_location)
                        success += 1
                    except (IndexError, ValueError):
                        logger.info(f"Case swapping failed with "
                                    f"{new_download_url}, just try another"
                                     " year instead")
                        continue
                    except requests.exceptions.HTTPError:
                        logger.error(f"Error when downloading from {new_download_url} "
                                 "- trying a different year")
                        continue
        else:
            # stop once you've successfully downloaded a GEBCO file
            break

    # handle the case where there are no valid URLs for the time range
    if success == 0:
        logger.error("No valid GEBCO files could be found for the years "
                     f" {", ".join(years_to_try)} - check that the GEBCO "
                     "convention hasn't changed, or change "
                     "GEBCO_YEAR_RECURSION")
        sys.exit()