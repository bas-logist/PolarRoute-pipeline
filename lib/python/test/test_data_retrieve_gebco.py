import logging
import pytest
from unittest.mock import patch
from requests.exceptions import HTTPError

from lib.python.data_retrieve_gebco import get_years_to_try_downloading, case_swap_last_gebco_only, extract_gebco_server_md5

LOGGER = logging.getLogger(__name__)

class TestGetYearsToTryDownloading:
    """
    Tests the function that makes a list of years to
    check for GEBCO data.
    """
    def test_straightforward_case(self, caplog):
        """
        CASE: It's 2026 and we only want to look 2 years into the past if a GEBCO is missing.
        EXPECT: A list like so, ["2026", "2025", "2024"]
        """
        current_year = "2026"
        recursion_depth = "3"

        output = get_years_to_try_downloading(current_year, recursion_depth)
        expect = ["2026", "2025", "2024"]

        assert output == expect

    def test_no_depth(self, caplog):
        """
        CASE: It's 2026 and the user has set the depth to 0
        EXPECT: A list that only contains "2026"
        """
        current_year = "2026"
        recursion_depth = "0"

        output = get_years_to_try_downloading(current_year, recursion_depth)
        expect = ["2026"]

        assert output == expect


class TestGebcoServerMd5:
    """
    Test function which extracts md5 sum from metadata for GEBCO files,
    provided by CEDA.
    """
    def test_standard_json(self, caplog):
        """
        CASE: Nice normal 2026 JSON-containing file is provided to parse.
        EXPECT: The md5sum is returned as a string without errors.
        """
        test_json_path = "lib/python/test/test_files/ceda_metadata_gebco_2026.json"
        test_downloaded_from = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf?json"
        expected = "e517925b1b3601f9608bae71661ec5e4"
        actual = extract_gebco_server_md5(test_json_path,
                                          test_downloaded_from)
        assert expected == actual

    def test_json_missing_key(self, caplog):
        """
        CASE: Important key is missing from the CEDA JSON.
        EXPECT: Function returns None.
        """
        # 'md5' removed from an entry in the following file
        test_json_path = "lib/python/test/test_files/ceda_broken_metadata_gebco_2026.json"
        test_downloaded_from = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf?json"
        actual = extract_gebco_server_md5(test_json_path,
                                          test_downloaded_from)
        assert actual is None

    def test_json_no_entries(self, caplog):
        """
        CASE: No entries for .nc files in the CEDA JSON.
        EXPECT: Function returns None.
        """
        test_json_path = "lib/python/test/test_files/ceda_no_nc_metadata_gebco_2026.json"
        test_downloaded_from = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf?json"
        actual = extract_gebco_server_md5(test_json_path,
                                          test_downloaded_from)
        assert actual is None

    def test_json_two_entries(self, caplog):
        """
        CASE: Two entries for .nc files in the CEDA JSON.
        EXPECT: Function returns None.
        """
        test_json_path = "lib/python/test/test_files/ceda_two_nc_metadata_gebco_2026.json"
        test_downloaded_from = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_2026/sub_ice_topography_bathymetry/netcdf?json"
        actual = extract_gebco_server_md5(test_json_path,
                                          test_downloaded_from)
        assert actual is None


class TestCaseSwapGebcoUrl:
    """
    Testing that case swapping works for GEBCO.
    Here because the string operations are a bit zany.
    """
    def test_swap_upper_to_lowercase(self, caplog):
        """
        CASE: Feed in an upper case GEBCO file name.
        EXPECT: Just the last occurrence is made lower-case.
        """
        url_to_swap = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_CURRENTYEAR/sub_ice_topography_bathymetry/netcdf/GEBCO_CURRENTYEAR_sub_ice.nc"
        expect = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_CURRENTYEAR/sub_ice_topography_bathymetry/netcdf/gebco_CURRENTYEAR_sub_ice.nc"
        actual = case_swap_last_gebco_only(url_to_swap)
        assert expect == actual

    def test_swap_lower_to_uppercase(self, caplog):
        """
        CASE: Feed in a lower case GEBCO file name.
        EXPECT: Just the last occurrence is made upper-case.
        """
        url_to_swap = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_CURRENTYEAR/sub_ice_topography_bathymetry/netcdf/gebco_CURRENTYEAR_sub_ice.nc"
        expect = "https://data.ceda.ac.uk/bodc/gebco/global/gebco_CURRENTYEAR/sub_ice_topography_bathymetry/netcdf/GEBCO_CURRENTYEAR_sub_ice.nc"
        actual = case_swap_last_gebco_only(url_to_swap)
        assert expect == actual