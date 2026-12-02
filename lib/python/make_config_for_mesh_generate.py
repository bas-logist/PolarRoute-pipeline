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
AMSR_DATA_FOLDER = os.getenv("AMSR_DATA_FOLDER")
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
    
    # get GEBCO details
    gebco_file_name = parse_gebco_filename_from_file(GEBCO_PROCESSED_FILE_NAME_STORE)
    gebco_default_params = json.load(GEBCO_DEFAULT_PARAMS)

    # format the GEBCO data source for the final JSON config
    gebco_default_params["file"] = gebco_file_name
    gebco_data_source = {"loader": "GEBCO", "params": gebco_default_params}

    # get AMSR details
    amsr_default_params = json.load(AMSR_DEFAULT_PARAMS)

    # format the AMSR data source for the final JSON config
    #TODO: passing the folder - might need to append hemisphere
    #TODO: hemisphere logic... and I'll need to make as many sections as there are hemispheres
    amsr_default_params["folder"] = AMSR_DATA_FOLDER
    amsr_default_params["hemisphere"] = "hemisphere"
    amsr_data_source = {"loader": "amsr", "params": gebco_default_params}

    # format final JSON
    output_dict = {
        "region": region_details,
        "data_sources": [gebco_data_source, amsr_data_source],
        "splitting": splitting_details
    }
    # TODO: write out to MESH_CONFIG_FULLPATH

if __name__ == "__main__":
    main()
