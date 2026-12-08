import logging
import json


# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)


def convert_cylc_env_to_python_dict(env_var: str):
    """
    Cylc turns double-quotes into single-quotes. Do string replace before
    using json.loads, to create a Python dictionary.
    """
    env_var = env_var.replace("\'", "\"")
    env_var_loaded = json.loads(env_var)
    logger.info("Loaded environment variable:")
    logger.info(env_var_loaded)
    return env_var_loaded


def correct_types_in_region_dict(region_dict):
    """
    set-file needs everything to be strings by default, which is a problem, 
     as MeshiPhi expects certain data types.
    Correct the types prior to writing out to a JSON config file.
    """
    need_to_be_floats = ["lat_min", "lat_max", "long_min", "long_max", "cell_width", "cell_height"]
    need_to_be_string = ["start_time", "end_time"]
    required = ["lat_min", "lat_max", "long_min", "long_max", "cell_width", "cell_height", "start_time", "end_time"]

    for key, value in region_dict.items():
        if key in need_to_be_string:
            region_dict[key] = str(value)
        elif key in need_to_be_floats:
            region_dict[key] = float(value)

    for i in required:
        if i not in region_dict:
            err_msg = f"Missing mandatory value for region config: {i}"
            logger.error(err_msg)
            raise KeyError(err_msg)
    
    return region_dict


def correct_types_in_splitting_dict(splits: dict):
    """
    Make sure that the splitting dictionary contents, from the set file,
    are converted to their correct, MeshiPhi-compatible types.
    """
    need_to_be_ints = ["split_depth", "minimum_datapoints"]

    for key, value in splits.items():
        if key in need_to_be_ints:
            splits[key] = int(value)
    return splits


def correct_types_in_vessel_dict(vessel: dict):
    """
    set-file needs everything to be strings by default, which is a problem, 
    as PolarRoute expects certain data types.
    Correct the types prior to writing out to a JSON config file.
    Based on: https://github.com/bas-logist/PolarRoute/blob/v1.2.0/polar_route/config_validation/vessel_schema.py
    """
    need_to_be_string = ["vessel_type", "unit"]
    need_to_be_float = ["max_speed", "beam", "force_limit", "max_ice_conc", "min_depth", "max_wave"]
    need_to_be_bool = ["neighbour_splitting"]
    need_to_be_list_of_strings = ["excluded_zones"]
    required = ["vessel_type", "max_speed", "unit"]

    for key, value in vessel.items():
        if key in need_to_be_string:
            vessel[key] = str(value)
        elif key in need_to_be_float:
            vessel[key] = float(value)
        elif key in need_to_be_bool:
            vessel[key] = bool(value)
        elif key in need_to_be_list_of_strings:
            vessel[key] = [str(i) for i in value]

    for i in required:
        if i not in vessel:
            err_msg = f"Missing mandatory value for vessel config: {i}"
            logger.error(err_msg)
            raise KeyError(err_msg)
        
    return vessel    
