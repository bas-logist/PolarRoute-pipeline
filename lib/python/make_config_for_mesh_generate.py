import os
import logging
import json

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
AMSR_DATA_FOLDER_NORTH = os.getenv("AMSR_DATA_FOLDER_NORTH")
AMSR_DATA_FOLDER_SOUTH = os.getenv("AMSR_DATA_FOLDER_SOUTH")
# the output file
MESH_CONFIG_FULLPATH = os.getenv("MESH_CONFIG_FULLPATH")


def convert_cylc_env_to_python_dict(env_var: str):
    """
    We can't just read our env variables straight to JSON  because cylc turns
     double-quotes into single-quotes. Do string replace first.
    """
    env_var = env_var.replace("\'", "\"")
    env_var_loaded = json.loads(env_var)
    logger.info("Loaded environment variable:")
    logger.info(env_var_loaded)
    return env_var_loaded


def parse_gebco_filename_from_file(file_containing_name: str):
    """
    Have to get a lot of names of files FROM files (because they could 
    change year, date, e.t.c between runs...)
    """
    with open(file_containing_name, "r") as name_store:
        file_name = name_store.readline()
    return file_name

def create_amsr_section(amsr_default_params: dict, data_folder: str,
                        region: str):
    """
    Create an AMSR entry for the 'data_sources' section
    of the config.
    """
    amsr_default_params_regional = amsr_default_params.deepcopy()
    amsr_default_params_regional["folder"] = data_folder
    amsr_default_params_regional["hemisphere"] = region
    return amsr_default_params_regional


def main():
    # grab the lat-lon dictionary from the user's set-file inputs
    regions = convert_cylc_env_to_python_dict(REGIONS)
    region_details = regions["REGION"]

    # add defaults to lat-lon dictionary
    region_details["start_time"] = "TODAY - 3"
    region_details["end_time"] = "TODAY - 1"

    # rejig user input so the splitting info is in its own dictionary
    splitting_details = {
        "split_depth": region_details["split_depth"],
        "minimum_datapoints": region_details["minimum_datapoints"]
        }
    del region_details["split_depth"]
    del region_details["minimum_datapoints"]
    
    # get GEBCO details, and format GEBCO source for JSON
    gebco_file_name = parse_gebco_filename_from_file(GEBCO_PROCESSED_FILE_NAME_STORE)
    gebco_default_params = json.load(GEBCO_DEFAULT_PARAMS)
    gebco_default_params["file"] = gebco_file_name
    gebco_data_source = {"loader": "GEBCO", "params": gebco_default_params}

    # get AMSR details, and format the AMSR data source for the final JSON config
    # just pass 'north' and 'south' files together for now, until told otherwise
    amsr_default_params = json.load(AMSR_DEFAULT_PARAMS)
    amsr_default_params_north = create_amsr_section(
        amsr_default_params, AMSR_DATA_FOLDER_NORTH, "north"
        )
    amsr_default_params_south = create_amsr_section(
        amsr_default_params, AMSR_DATA_FOLDER_SOUTH, "south"
        )
    amsr_data_source_north = {"loader": "amsr", "params": amsr_default_params_north}
    amsr_data_source_south = {"loader": "amsr", "params": amsr_default_params_south}

    # format final JSON
    output_dict = {
        "region": region_details,
        "data_sources": [gebco_data_source, amsr_data_source_north, amsr_data_source_south],
        "splitting": splitting_details
    }
    # TODO: write out to MESH_CONFIG_FULLPATH

if __name__ == "__main__":
    main()
