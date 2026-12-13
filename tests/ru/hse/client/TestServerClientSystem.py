import os
import time
from pathlib import Path
from random import randint
from subprocess import PIPE, Popen, TimeoutExpired

import pytest
import requests

from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.Client import Client


LOCAL_SERVER_URL = "http://127.0.0.1:7000"


def _wait_for_register(server_url: str, process: Popen, timeout_s: float = 12.0) -> None:
    deadline = time.monotonic() + timeout_s
    url = f"{server_url}/register"
    while time.monotonic() < deadline and process.poll() is None:
        try:
            response = requests.post(url, json={}, timeout=0.3)
        except requests.RequestException:
            response = None
        if response is not None and response.status_code == 200:
            reply = OperationResponse.from_string(response.text)
            if reply.code == OperationResponse.NOT_LOGGED:
                return
        time.sleep(0.1)

    if process.returncode is not None:
        raise RuntimeError(f"Java server stopped with code {process.returncode}")
    raise RuntimeError(f"POST /register on {server_url} did not become ready")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = project_root / "server"
        jar_path = server_dir / "HomeTask04Java.jar"

        process = Popen(
            ["java", "-jar", jar_path.name],
            cwd=str(server_dir),
            stdin=PIPE,
            stdout=PIPE,
            stderr=PIPE,
            text=True,
        )

        try:
            _wait_for_register(LOCAL_SERVER_URL, process)
            yield "local-server"
        finally:
            try:
                process.communicate(input="stop\n", timeout=5)
            except TimeoutExpired:
                process.terminate()
                try:
                    process.communicate(timeout=3)
                except TimeoutExpired:
                    process.kill()
                    process.communicate()

    def setup_method(self):
        server_url = os.getenv("SERVER_URL") or LOCAL_SERVER_URL
        self.client = Client(server_url, None)

    def test_client_register_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        #act
        account = self.client.register(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)

    def test_client_login_success(self):
        #arrange
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        #act
        account = self.client.login(login, "somePassword")

        #assert
        assert account is not None
        assert account.active_session is not None

        self.client.logout(account)