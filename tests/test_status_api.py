import json
import unittest
from urllib.request import urlopen
from urllib.error import URLError
import time
import subprocess
#this class is a unit test for the status API endpoint. 
# It uses the unittest framework to define a test case that checks the response from the /status endpoint of the server. 
# The test sends a GET request to the endpoint and verifies that the response status is 200 (OK) and that the expected keys are present in the JSON response body.
class StatusApiScenario(unittest.TestCase):
    # class attribute BASE_URL is defined to store the base URL of the server being tested.
    BASE_URL = "http://localhost:8081"

    # why self? In Python, self is a reference to the current instance of the class. It is used to access instance variables and methods within the class. 
    # In this case, self.BASE_URL refers to the BASE_URL attribute of the StatusApiScenario class instance.
    # dict is a built-in data type in Python that represents a collection of key-value pairs. 
    # In this context, the get_endpoint method returns a dictionary containing the parsed JSON response from the specified endpoint.
    def get_endpoint(self, path: str) -> dict:
        # why we use {} ? { } is used to create a formatted string (f-string) in Python. 
        # It allows you to embed expressions inside string literals, which are evaluated at runtime and formatted using the specified format. In this case, {self.BASE_URL} and {path} are placeholders that will be replaced with the values of self.BASE_URL and path, respectively, when the string is created.
        url = f"{self.BASE_URL}{path}"
        with urlopen(url, timeout=3) as response:
            http_code = response.status
            # this body is constructed by reading the response from the server and parsing it as JSON.
            body = json.load(response)
            """
            this path returns you this response body:
            {
            "status": "up",
            "alert_active": false,
            "consecutive_failures": 0,
            "current_outage_seconds": null
            }
            """

        return http_code, body

    def wait_for_status(self, expected_status: str, expected_alert: bool) -> dict:
        # this method is used to wait for a specific status from the /status endpoint of the server. 
        # It repeatedly sends GET requests to the endpoint until the expected status and alert values are received or a timeout occurs.
        deadline = time.monotonic() + 30 # monotonic time is used to avoid issues with system clock changes. It ensures that the timeout is based on elapsed time rather than wall-clock time.
        last_observation = "No response received"
        while time.monotonic() < deadline:
            try:
                http_code, body = self.get_endpoint("/status")
            except (URLError, TimeoutError) as error:
                last_observation = str(error)
            else:
                last_observation = f"HTTP {http_code}, body: {body}"
                if (

                    http_code == 200
                    and body["status"] == expected_status
                    and body["alert_active"] is expected_alert
                ):
                    return body
            time.sleep(1)
        self.fail(
            f"Expected status '{expected_status}' with alert_active={expected_alert} not observed within 30 seconds. Last observation: {last_observation}"
        )

    def test_api_is_alive(self):
    # This test method checks if the /status endpoint of the server is alive and returns the expected response.
        http_code, body = self.get_endpoint("/healthz")
        # when we use assertEqual? assertEqual is a method provided by the unittest framework in Python. 
        # It is used to check if two values are equal. If the values are not equal, the test will fail, and an error message will be displayed. 
        # In this case, it checks if the HTTP response code is 200 (OK) and if the response body contains the expected keys.
        self.assertEqual(http_code, 200)
        # we use assertEqual to check if the response body is equal to the expected dictionary {"status": "ok"}.
        self.assertEqual(body, {"status": "ok"}) 

    def test_status_is_healthy(self):
        body = self.wait_for_status("up", expected_alert=False)

        # := is the walrus operator, which allows you to assign a value to a variable as part of an expression.
        # an expression that checks if the "status" key in the response body is equal to "up".
        self.assertEqual(body["consecutive_failures"], 0)
        self.assertIsNone(body["current_outage_seconds"])


    def compose(self, *args):
        command = [
            "docker", "compose",
            "-f", "compose.yaml",
            "-f", "compose.api.yaml",
            *args,
        ]
        subprocess.run(command, check=True, timeout=30)

    def test_redis_outage_and_recovery(self):
        # this test method simulates a Redis outage and recovery scenario. 
        # It first waits for the status to be "up" with no active alert, then simulates a Redis outage by stopping the Redis service.
        # After that, it waits for the status to change to "down" with an active alert, 
        # and finally simulates the recovery of the Redis service and waits for the status to return to "up" with no active alert.
        self.wait_for_status("up", expected_alert=False)
        #where you got compose from? compose is likely a method defined elsewhere in the test suite or inherited from a base class.
        self.addCleanup(self.compose, "start", "redis")  # Ensure Redis is brought back up after the test
        self.compose("stop", "redis")  # Simulate Redis outage
        outage = self.wait_for_status("down", expected_alert=True)
        self.assertGreaterEqual(outage["consecutive_failures"], 3)
