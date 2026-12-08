import os
import logging
import json
import sys
from pathlib import Path
from decimal import Decimal
from polar_route.utils import json_str

# setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

VESSEL = os.getenv("VESSEL")
VESSELS = os.getenv("VESSELS")
VESSEL_CONFIG_FULLPATH = os.getenv("VESSEL_CONFIG_FULLPATH")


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


def correct_types_in_vessel_dict(vessel: dict):
    """
    set-file needs everything to be strings by default, which is a problem, 
    as PolarRoute expects certain data types.
    Correct the types prior to writing out to a JSON config file.
    Based on: https://github.com/bas-logist/PolarRoute/blob/v1.2.0/polar_route/config_validation/vessel_schema.py
    """
    need_to_be_ints = []
    need_to_be_floats = ["max_speed", "beam", "force_limit", "max_ice_conc", "min_depth", "max_wave"]
    need_to_be_bool = ["neighbour_splitting"]
    # TODO: check whether I need to transform arrays too
    need_to_be_list_of_strings = ["excluded_zones"]

    for key, value in vessel.items():
        if key in need_to_be_ints:
            vessel[key] = int(value)
        elif key in need_to_be_floats:
            vessel[key] = float(value)
        elif key in need_to_be_bool:
            vessel[key] = bool(value)
    return vessel    


def main():
    logger.info("Loading the VESSELS cylc variable")
    vessels = convert_cylc_env_to_python_dict(VESSELS)
    vessel_details = vessels["VESSEL"]
    vessel_details = correct_types_in_vessel_dict(vessel_details)
    logger.info("Creating a config file for mesh_generate for vessel:")
    logger.info(vessel_details)

    # format final JSON
    # it's simpler than the region one
    output_dict = {str(VESSEL): vessel_details}

    # write out to VESSEL_CONFIG_FULLPATH
    logger.info("Vessel mesh generation config created: ")
    logger.info(output_dict)
    logger.info("Writing vessel mesh generation config to: {VESSEL_CONFIG_FULLPATH}")
    with open(VESSEL_CONFIG_FULLPATH, "w") as outpath:
        json.dump(output_dict, outpath, indent=4)

if __name__ == "__main__":
    main()