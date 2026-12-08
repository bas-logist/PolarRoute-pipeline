import os
import logging
import json

from utils.set_file_utils import convert_cylc_env_to_python_dict, \
    correct_types_in_vessel_dict


# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

VESSEL = os.environ["VESSEL"]
VESSELS = os.environ["VESSELS"]
VESSEL_CONFIG_FULLPATH = os.environ["VESSEL_CONFIG_FULLPATH"]

def main():
    logger.info("Loading the VESSELS cylc variable")
    vessels = convert_cylc_env_to_python_dict(VESSELS)
    vessel_details = vessels[VESSEL]
    vessel_details = correct_types_in_vessel_dict(vessel_details)

    # write out final JSON to VESSEL_CONFIG_FULLPATH
    logger.info("Vessel configuration dictionary for PolarRoute created: ")
    logger.info(vessel_details)
    logger.info("Writing vessel configuration to: {VESSEL_CONFIG_FULLPATH}")
    with open(VESSEL_CONFIG_FULLPATH, "w") as outpath:
        json.dump(vessel_details, outpath, indent=4)

if __name__ == "__main__":
    main()