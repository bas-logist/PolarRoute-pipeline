import os
import logging
import sys
from utils.set_file_utils import convert_cylc_env_to_python_dict, \
    correct_types_in_region_dict, correct_types_in_vessel_dict

# setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(asctime)s %(message)s')
logger = logging.getLogger(__name__)

REGIONS = os.getenv("REGIONS")
VESSELS = os.getenv("VESSELS")
REGIONS_VESSELS = os.getenv("REGIONS_VESSELS")


def main():
    """
    Check that every region in REGIONS has at least one counterpart in REGIONS_VESSELS, and vice versa
    Otherwise, we'll get failures further downstream
    """
    logger.info("Start validate_set_file")

    regions = convert_cylc_env_to_python_dict(REGIONS)
    vessels = convert_cylc_env_to_python_dict(VESSELS)
    regions_vessels = convert_cylc_env_to_python_dict(REGIONS_VESSELS)

    # use set comparison to see if every region is cross-referenced between REGIONS and REGION_VESSELS
    if set(regions.keys()) != {i["region"] for i in regions_vessels}:
        logger.error("Some of the regions in set-file REGIONS are missing " \
        "from REGIONS_VESSELS or vice versa - please check your set-file")
        logger.error("Validation failed")
        sys.exit()
    else:
        logger.info("Region validation passed")

    # use set comparison to see if every vessel is cross-references between VESSELS and REGIONS_VESSELS
    if set(vessels.keys()) != {i["vessel"] for i in regions_vessels}:
        logger.error("Some of the vessels in set-file VESSELS are missing " \
                     "from REGIONS_VESSELS or vice versa - please check your set-file")
        logger.error("Validation failed")
        sys.exit()
    else:
        logger.info("Region validation passed")

    # check that types in 'regions' and 'vessels' can cast to the type we need later
    try:
        regions = correct_types_in_region_dict(regions)
    except:
        logger.error("Some entries in the REGIONS dictionary can't be \
                     converted to MeshiPhi-compatible data types, please \
                     check for typos.")
        sys.exit()
    
    try:
        vessels = correct_types_in_vessel_dict(vessels)
    except:
        logger.error("Some entries in the VESSELS dictionary can't be \
                     converted to PolarRoute-compatible data types, please \
                     check for typos.")
        sys.exit()


if __name__ == "__main__":
    main()