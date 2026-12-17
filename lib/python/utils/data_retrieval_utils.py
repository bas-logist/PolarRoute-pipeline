import hashlib
import logging
from pathlib import Path
import xarray as xr

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)


def write_filename_to_file(file_containing_name: str, name_to_write: str):
    """
    Have to write a lot of names of files TO files (because they could 
    change year, date, e.t.c between runs...)
    """
    with open(file_containing_name, "w+") as name_store:
        name_store.writelines(name_to_write)


def check_existing_netcdf_file_validity(netcdf_fullpath: str):
    """
    Controls checking whether processed/raw netCDFs already exist
    at their specified file location. Mainly written for GEBCO files,
    which get their names written to a store.
    Returns 'True' if one exists already and is valid, else, 'False'.
    """
    if Path(netcdf_fullpath).is_file():
        # the path exists, check validity
        logger.info(f"A file already exists at {netcdf_fullpath} - "
                    "check it loads correctly and isn't truncated")
        try:
            netcdf = xr.open_dataset(netcdf_fullpath)
            return True
        except Exception as e:
            logger.error(e)
            logger.error("Existing file doesn't open as a netCDF - re-download"
                         " the raw file")
            return False

    else: 
        # file doesn't exist yet
        return False


def md5(filename):
    """
    create md5sum checksum for any file
    """
    hash_md5 = hashlib.md5()
    with open(filename, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()