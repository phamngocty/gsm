import unittest
from unittest.mock import patch
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gsm.api_utils import upload_or_update_github_file

class TestApiUtilsWeb(unittest.TestCase):
    @patch("gsm.api_utils.requests.put")
    @patch("gsm.api_utils.requests.get")
    def test_upload_or_update_github_file_success(self, mock_get, mock_put):
        # Giả lập file đã tồn tại trên repo với sha="abc123sha"
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {"sha": "abc123sha"}

        # Giả lập cập nhật thành công 200 OK
        mock_put.return_value.status_code = 200
        mock_put.return_value.json.return_value = {"content": {"name": "index.html"}}

        # Sử dụng một file có thật trong repo
        import os
        sample_file = os.path.abspath(__file__)

        success, err = upload_or_update_github_file(
            token="ghp_test_token",
            owner="phamngocty",
            repo="tymapwebside",
            path_in_repo="index.html",
            local_file_path=sample_file,
            commit_message="docs: update index.html"
        )

        self.assertTrue(success)
        self.assertIsNone(err)
        mock_put.assert_called_once()
        call_kwargs = mock_put.call_args[1]
        self.assertEqual(call_kwargs["json"]["sha"], "abc123sha")
        self.assertEqual(call_kwargs["json"]["message"], "docs: update index.html")

if __name__ == "__main__":
    unittest.main()
