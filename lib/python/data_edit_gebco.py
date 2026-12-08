import os
import xarray as xr
import logging
from pathlib import Path
import sys

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

GEBCO_RETRIEVED_FILE_NAME_STORE = os.getenv("GEBCO_RETRIEVED_FILE_NAME_STORE")
GEBCO_PROCESSED_FILE_NAME_STORE = os.getenv("GEBCO_PROCESSED_FILE_NAME_STORE")
PROCESSED_OUTPUT_DIRECTORY = os.getenv("PROCESSED_OUTPUT_DIRECTORY")
PROCESSED_OUTPUT_FILENAME_PREFIX = os.getenv("PROCESSED_OUTPUT_FILENAME_PREFIX")
KEEP_VARS = os.getenv("KEEP_VARS")


def open_dataset_with_error_handling(file_path: str, file_descriptor: str):
    """
    Just open the provided filepath with xarray and return it as a dataset.
    Log potential errors.
    """
    try:
        output = xr.open_dataset(file_path)
        return output
    except FileNotFoundError as e:
        logger.critical(f"GEBCO {file_descriptor} file does not exist: {file_path}.\
                        Please address this to resume pipeline functioning")
        logger.critical(e)
        sys.exit()
    except ValueError as e:
        logger.critical(f"GEBCO {file_descriptor} file is not a valid NC file: {file_path}.\
                        Please address this to resume pipeline functioning")
        logger.critical(e)
        sys.exit()


def check_gebco_netcdf_validity(keep_variables: list[str], netcdf_dataset: xr.Dataset):
    """
    Check that the GEBCO file contains only those variables we expect.
    If anything is unexpected, log an error and shut down the pipeline.
    """
    dataset_vars = [i.name for i in netcdf_dataset.data_vars]
    if set(dataset_vars) != set(keep_variables):
        # the processed file is missing necessary columns, or has invalid ones
        logger.critical("GEBCO processed file has invalid columns. " \
        "Please address this to resume pipeline functioning")
        return False
    else:
        logger.info("GEBCO processed file contains only the expected columns, " \
        "proceeding: " + dataset_vars.join(", "))
        return True

def drop_gebco_netcdf_vars(keep_variables: list[str], netcdf_dataset: xr.Dataset):
    """
    Drop unnecessary NetCDF GEBCO variables.
    """
    dataset_vars = [i.name for i in netcdf_dataset.data_vars]
    remove_vars = list(set(dataset_vars) - set(keep_variables))
    logger.info("Dropping unused variables from GEBCO file prior to use: " 
            + remove_vars.join(", "))
    dataset = netcdf_dataset.drop_vars(remove_vars)
    return dataset


def write_gebco_filename_to_file(file_containing_name: str, name_to_write: str):
    """
    Have to write a lot of names of files TO files (because they could 
    change year, date, e.t.c between runs...)
    """
    with open(file_containing_name, "w+") as name_store:
        name_store.writelines(name_to_write)


def parse_gebco_filename_from_file(file_containing_name: str):
    """
    Have to get a lot of names of files FROM files (because they could 
    change year, date, e.t.c between runs...)
    """
    try:
        with open(file_containing_name, "r") as name_store:
            content = name_store.readlines()
            file_name = Path(content[0])
        return file_name
    except FileNotFoundError:
        # there can be valid reasons for this file to not exist yet
        # return None
        logger.info(f"File not found: {file_containing_name}")
        return None


def main():
    """
    GEBCO netCDF files need editing before use, as MeshiPhi can't handle 'extra' variables.
    First, get the names of the raw GEBCO file as-downloaded, and the name of the processed
    GEBCO, if it already exists for some reason.
    If a GEBCO processed file doesn't already exist, open the raw netCDF dataset, and
    drop unnecessary values from the dataset. Write the final result to a file.

    If a GEBCO processed file DOES exist, check that it only has the desired variables.
    Raise warnings otherwise.
    """
    # get the name of the raw GEBCO file we're supposed to be post-processing
    raw_file = parse_gebco_filename_from_file(GEBCO_RETRIEVED_FILE_NAME_STORE)
    if not raw_file:
        logger.error(f"A raw GEBCO file isn't available for 'data_edit_gebco' \
                     in the filename storage: {GEBCO_RETRIEVED_FILE_NAME_STORE}. \
                        Please check earlier retrieval pipeline steps.")
        sys.exit()

    # if a processed GEBCO file already exists in our datastore, skip this
    # pipeline step. If it doesn't exist, make it by processing our raw file.
    raw_file_year = str(raw_file).split("_")[-1].split(".")[0]
    processed_file_path = f"{PROCESSED_OUTPUT_DIRECTORY}/"\
        f"{PROCESSED_OUTPUT_FILENAME_PREFIX}_{raw_file_year}.nc"

    if Path(processed_file_path).is_file():
        # note we don't do further validity checks here because
        # PROCESSED_OUTPUT_DIRECTORY should be a high-control data area
        logger.info(f"A GEBCO processed file {processed_file_path} already exists")
        write_gebco_filename_to_file(GEBCO_PROCESSED_FILE_NAME_STORE, processed_file_path)
    else:
        # Processed output doesn't exist yet - create it by dropping columns from the raw input
        dataset = open_dataset_with_error_handling(str(raw_file), "raw")
        dataset = drop_gebco_netcdf_vars(KEEP_VARS, dataset)
        dataset.to_netcdf(processed_file_path)
        # now write the GEBCO outpath to a handy file so later steps can find it
        write_gebco_filename_to_file(GEBCO_PROCESSED_FILE_NAME_STORE, processed_file_path)


if __name__ == "__main__":
    main()
