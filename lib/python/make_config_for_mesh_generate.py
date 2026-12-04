import copy
import os
import logging
import json
import sys
from pathlib import Path


# setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# lots of inputs - region information, plus default settings for many
# MeshiPhi loaders
REGION = os.getenv("REGION")
REGIONS = os.getenv("REGIONS")
GEBCO_PROCESSED_FILE_NAME_STORE = os.getenv("GEBCO_PROCESSED_FILE_NAME_STORE")
GEBCO_DEFAULT_PARAMS = os.getenv("GEBCO_DEFAULT_PARAMS")
AMSR_DEFAULT_PARAMS = os.getenv("AMSR_DEFAULT_PARAMS")
AMSR_DIRECTORY = os.getenv("AMSR_DIRECTORY")
DUACS_DEFAULT_PARAMS = os.getenv("DUACS_DEFAULT_PARAMS")
DUACS_DATA_FOLDER = os.getenv("DUACS_DATA_FOLDER")
# the output file
MESH_CONFIG_FULLPATH = os.getenv("MESH_CONFIG_FULLPATH")


def convert_cylc_env_to_python_dict(env_var: str):
    """
    set-file needs everything to be strings by default, and cylc also likes
    to turn single quotes into double quotes.
    Do string replace on the single-quotes so we can make the dictionary.
    """
    env_var = env_var.replace("\'", "\"")
    env_var_loaded = json.loads(env_var)
    logger.info("Loaded environment variable:")
    logger.info(env_var_loaded)
    return env_var_loaded


# TODO: correct the types for the set-file entry for the region
def correct_types_in_region_dict(region_dict):
    """
    set-file needs everything to be strings by default, which is a problem 
     as MeshiPhi expects certain data types.
     Correct the types prior to writing out to a JSON config file.

     Example:
     Failed validating 'type' in schema['properties']['splitting']['properties']['split_depth']:
    {'type': 'integer'}

    On instance['splitting']['split_depth']:
    '6'

    """
    pass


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


def create_amsr_section(amsr_default_params: dict, data_folder: str,
                        region: str):
    """
    Create an AMSR entry for the 'data_sources' section
    of the config.
    """
    valid_regions = ["north", "south"]
    if region not in valid_regions:
        logger.error(
            f"Invalid region provided for create_amsr_section: \
                you provided {region}, permitted values are \
                    {valid_regions.join(", ")}"
            )
        raise ValueError
    amsr_default_params_regional = copy.deepcopy(amsr_default_params)
    amsr_default_params_regional["folder"] = f"{data_folder}/{region}"
    amsr_default_params_regional["hemisphere"] = region
    logger.info(f"Formatted AMSR sea ice data section for {region} as: ")
    logger.info(amsr_default_params_regional)
    return amsr_default_params_regional


def main():
    # grab the lat-lon dictionary from the user's set-file inputs
    logger.info("Loading the REGIONS cylc variable")
    regions = convert_cylc_env_to_python_dict(REGIONS)
    region_details = regions[REGION]
    region_details = correct_types_in_region_dict(region_details)
    logger.info("Creating a config file for mesh_generate for region:")
    logger.info(region_details)

    # add defaults to lat-lon dictionary
    region_details["start_time"] = "TODAY - 3"
    region_details["end_time"] = "TODAY - 1"

    # rejig user input so the splitting info is in its own dictionary
    logger.info("Formatting the 'splitting' section of the JSON")
    splitting_details = {
        "split_depth": region_details["split_depth"],
        "minimum_datapoints": region_details["minimum_datapoints"]
        }
    del region_details["split_depth"]
    del region_details["minimum_datapoints"]
    
    # get GEBCO details, and format GEBCO source for JSON
    logger.info("Formatting the 'gebco' data source section of the JSON")
    gebco_file_name = parse_gebco_filename_from_file(GEBCO_PROCESSED_FILE_NAME_STORE)
    with open(GEBCO_DEFAULT_PARAMS) as gebco_f:
        gebco_default_params = json.load(gebco_f)

    gebco_default_params["file"] = str(gebco_file_name)
    gebco_data_source = {"loader": "GEBCO", "params": gebco_default_params}

    # get AMSR details, and format the AMSR data source for the final JSON config
    # just pass 'north' and 'south' files together for now, until told otherwise
    logger.info("Formatting the 'amsr' data source sections of the JSON")
    with open(AMSR_DEFAULT_PARAMS) as amsr_f:
        amsr_default_params = json.load(amsr_f)

    try:
        amsr_default_params_north = create_amsr_section(
            amsr_default_params, AMSR_DIRECTORY, "north"
            )
        amsr_default_params_south = create_amsr_section(
            amsr_default_params, AMSR_DIRECTORY, "south"
            )
    except ValueError:
        # logged error in create_amsr_section(), so just exit
        sys.exit()

    amsr_data_source_north = {"loader": "amsr", "params": amsr_default_params_north}
    amsr_data_source_south = {"loader": "amsr", "params": amsr_default_params_south}

    # get DUACS details, and format the DUACS source for the final JSON config
    logger.info("Formatting the 'duacs_currents' data source section of the JSON")
    with open(DUACS_DEFAULT_PARAMS) as duacs_f:
        duacs_default_params = json.load(duacs_f)
    duacs_default_params["folder"] = DUACS_DATA_FOLDER
    duacs_data_source = {"loader": "duacs_currents", "params": duacs_default_params}

    # format final JSON
    output_dict = {
        "region": region_details,
        "data_sources": [
            gebco_data_source,
            amsr_data_source_north,
            amsr_data_source_south,
            duacs_data_source
            ],
        "splitting": splitting_details
    }
    
    # write out to MESH_CONFIG_FULLPATH
    logger.info("Mesh generation config created: ")
    logger.info(output_dict)
    logger.info(f"Writing mesh generation config to: {MESH_CONFIG_FULLPATH}")
    with open(MESH_CONFIG_FULLPATH, "w") as outpath:
        json.dump(output_dict, outpath, indent=4)

if __name__ == "__main__":
    main()
