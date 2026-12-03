import os
import logging
import sys
import json

# setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

REGIONS = os.getenv("REGIONS")
VESSELS = os.getenv("VESSELS")
REGIONS_VESSELS = os.getenv("REGIONS_VESSELS")

def convert_cylc_env_to_python_dict(env_var: str):
    """
    We can't just read our env variables straight to JSON because cylc turns
     double-quotes into single-quotes. Do string replace first.
    """
    env_var = env_var.replace("\'", "\"")
    env_var_loaded = json.loads(env_var)
    logger.info("Loaded environment variable:")
    logger.info(env_var_loaded)
    return env_var_loaded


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

if __name__ == "__main__":
    main()