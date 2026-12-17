import logging
import pytest
from unittest.mock import patch
from requests.exceptions import HTTPError

from lib.python.data_retrieve_gebco import get_years_to_try_downloading, case_swap_last_gebco_only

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


# class TestCaseSwapUrls:
#     #TODO: can't currently get this to work due to
#     # import issues with utils.
#     """
#     We sometimes have to change the case of the 
#     URL for GEBCO downloads. Test this works.
#     """
#     def test_straightforward_case(self, caplog):
#         """
#         CASE: URL start with upper case GEBCO.
#         EXPECT: URL instance of 'gebco' is changed just once, in the filename.
#         """
#         current_url = 
#         expected_url =

#         assert case_swap_last_gebco_only(current_url) == expected_url