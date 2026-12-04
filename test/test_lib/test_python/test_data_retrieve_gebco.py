import logging
import pytest
from unittest.mock import patch
from requests.exceptions import HTTPError
from lib.python.data_retrieve_gebco import *

LOGGER = logging.getLogger(__name__)

class TestDownloadGebcoForCurrentYear:
    """
    Tests the downloader for GEBCO data.
    """
    def test_downloads_ok_if_current_year_url_exists(self, caplog):
        """
        CASE: the GEBCO URL for the current year exists (we've mocked it). 
        EXPECT: the function tries to run requests, logs a message to say the download worked,
        then writes out to a file.
        """
        current_year = "2026"
        gebco_url_pattern = "doesn't_matter"
        raw_output_filename_prefix = "gebco_raw_download"
        raw_output_directory = "./test"

        caplog.set_level(logging.DEBUG)
        # set up: the GEBCO processed file doesn't already exist,
        # and requests.get 'works' on this made-up URL
        with patch("lib.python.data_retrieve_gebco.requests.get", autospec=True) as mock_requests_get, \
            patch("lib.python.data_retrieve_gebco.open") as mock_open:
            download_gebco_for_specified_year(
                current_year, 
                gebco_url_pattern,
                raw_output_filename_prefix,
                raw_output_directory
                )

            # test based on number of calls
            mock_requests_get.assert_called_once()
            mock_open.assert_called_once()

        # test based on what is logged
        output_filename = f"{raw_output_filename_prefix}_{current_year}.nc"
        assert f"Preparing to download GEBCO data from {gebco_url_pattern} to {raw_output_directory}/{output_filename}" in caplog.text
        assert f"Downloading GEBCO data from {gebco_url_pattern} to {raw_output_directory}/{output_filename}" in caplog.text
        assert f"GEBCO data finished saving to: {raw_output_directory}/{output_filename}" in caplog.text

    def test_function_raises_error_if_404(self, caplog):
        """
        CASE: there isn't a URL for the current year's data yet, but last year's data exists
        EXPECT: the function calls itself with the previous year, and downloads data from a working URL
        """
        current_year = "2026"
        gebco_url_pattern = "doesn't_matter"
        raw_output_filename_prefix = "gebco_raw_download"
        raw_output_directory = "./test"

        caplog.set_level(logging.DEBUG)
        # set up: the GEBCO processed file doesn't already exist,
        # and requests.get hits a 404 on this made-up URL
        with patch("lib.python.data_retrieve_gebco.requests.get", autospec=True) as mock_requests_get, \
            patch("lib.python.data_retrieve_gebco.open"):

            mock_resp = requests.models.Response()
            mock_resp.status_code = 404
            mock_requests_get.return_value = mock_resp

            with pytest.raises(HTTPError):
                download_gebco_for_specified_year(
                    current_year, 
                    gebco_url_pattern,
                    raw_output_filename_prefix,
                    raw_output_directory
                )

            # test based on number of calls
            mock_requests_get.assert_called_once()

            # test based on what is logged
            output_filename_current_year = f"{raw_output_filename_prefix}_{current_year}.nc"
            assert f"Preparing to download GEBCO data from {gebco_url_pattern} to " \
                f"{raw_output_directory}/{output_filename_current_year}" in caplog.text

            download_url = gebco_url_pattern.replace("CURRENTYEAR", str(current_year))
            assert f"404 error for URL {download_url} - trying earlier year" in caplog.text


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
