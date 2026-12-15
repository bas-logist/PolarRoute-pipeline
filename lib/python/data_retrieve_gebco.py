import os
from datetime import datetime
from dateutil.relativedelta import relativedelta
import sys
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry
import subprocess

from metadata_generate import md5 as metadata_md5
from utils.data_retrieval_utils import write_filename_to_file, \
    check_existing_netcdf_file_validity

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

GEBCO_URL_PATTERN = os.environ["GEBCO_URL_PATTERN"]
GEBCO_MD5_URL_PATTERN = os.environ["GEBCO_MD5_URL_PATTERN"]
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

def check_netcdf_md5sums(local_file_path: str, md5_url: str):
    """
    Compare the md5sum of the locally-downloaded file,
    to the md5sum retrieved for its counterpart in the CEDA endpoint.
    Return True if they match and False otherwise.
    """
    local_md5 = metadata_md5(local_file_path)
    # TODO retrieve the server file's md5 value and compare

def get_combos_to_try_downloading(years_to_try: list[str],
                                  gebco_url_pattern: str,
                                  gebco_md5_pattern: str,
                                  raw_output_directory: str,
                                  raw_output_filename_prefix: str):
    """
    For each combination of YEARS and CHANGES IN CASE,
    work out what the filepath(s) should be.
    Then can iterate over these more easily during validation/
    download steps.
    Each combination will form its own dictionary, in a list which
    is output at the end.
    """
    output_list = []
    for year in years_to_try:
        # 'normal' case first
        download_url = gebco_url_pattern.replace("CURRENTYEAR", str(year))
        md5_download_url = gebco_md5_pattern.replace("CURRENTYEAR", str(year))
        raw_fullpath = f"{raw_output_directory}/{raw_output_filename_prefix}_{year}.nc"
        output_list.append(
            {
                "year": year,
                "download_url": download_url,
                "md5_download_url": md5_download_url,
                "raw_fullpath": raw_fullpath
            }
        )
        # then cover the situation where the URL has 'gebco' in a new case
        # year, md5sum and fullpath should not change
        new_url_pattern = case_swap_last_gebco_only(gebco_url_pattern)
        new_download_url = new_url_pattern.replace("CURRENTYEAR", str(year))
        output_list.append(
            {
                "year": year,
                "download_url": new_download_url,
                "md5_download_url": md5_download_url,
                "raw_fullpath": raw_fullpath
            }
        )
    return output_list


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
    combos_to_try = get_combos_to_try_downloading(years_to_try)
    # TODO: find pretty way to print these to logs

    success = 0
    for combo in combos_to_try:
        if success == 0:
            logger.info(f"Looking at GEBCO files for year {combo["year"]}")
            # We're only looking at the raw GEBCO at this point. We assume
            # that both raw and processed GEBCO are kept - gives us the chance
            # to add md5sum checks for updates later, if they become available

            # Look for raw GEBCO file. If it exists, check the md5sum.
            valid_raw_gebco_file_exists = check_existing_netcdf_file_validity(
                combo["raw_fullpath"]
                )
            if valid_raw_gebco_file_exists:
                md5_match = check_netcdf_md5sums(combo["raw_fullpath"],
                                                 combo["md5_download_url"])
            else:
                md5_match = False

            if valid_raw_gebco_file_exists and md5_match:
                # store GEBCO file name somewhere that later workflow steps can access
                write_filename_to_file(GEBCO_RETRIEVED_FILE_NAME_STORE,
                                       combo["raw_fullpath"])
                success += 1
            else:
                # if the GEBCO for this year doesn't exist or the md5 doesn't match,
                # download the GEBCO file
                try:
                    output_location = download_gebco_wget(
                        combo["download_url"],
                        combo["raw_fullpath"]
                        )
                    # store GEBCO file name somewhere that later workflow steps can access
                    write_filename_to_file(
                        GEBCO_RETRIEVED_FILE_NAME_STORE,
                        output_location
                        )
                    # TODO: check new md5sum
                    success += 1
                except requests.exceptions.HTTPError as error:
                    logger.error(error)
                    logger.error(f"Error when downloading from {combo["download_url"]} "
                                 "- trying different year/letter case combination")
        else:
            # stop once you've successfully downloaded one GEBCO file
            break

    # handle the case where there are no valid URLs for the time range
    if success == 0:
        logger.error("No valid GEBCO files could be found for the years "
                     f" {", ".join(years_to_try)} - check that the GEBCO "
                     "naming convention hasn't changed, or change "
                     "GEBCO_YEAR_RECURSION")
        sys.exit()