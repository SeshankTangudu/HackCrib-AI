# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""
End-to-end integration test for the HackCrib AI workflow.

Starts the FastAPI server, sends a two-turn planning conversation,
and verifies that the workflow reaches the human approval interrupt.

Usage:
    uv run pytest tests/integration/test_e2e_workflow.py -v -s

Requirements:
    - A valid GOOGLE_API_KEY in .env with available quota
    - No other process already using port 8000
"""

import json
import os
import subprocess
import sys
import threading
import time

import pytest
import requests

BASE_URL = "http://127.0.0.1:8000"
RUN_SSE_URL = BASE_URL + "/run_sse"
AGENT_CARD_URL = BASE_URL + "/a2a/app/.well-known/agent-card.json"
HEADERS = {"Content-Type": "application/json"}


def _stream_output(pipe, prefix):
    for line in iter(pipe.readline, ""):
        print(f"[{prefix}] {line.strip()}", flush=True)


def _start_server():
    print("Starting uvicorn server...", flush=True)
    command = [
        sys.executable, "-u", "-m", "uvicorn",
        "app.fast_api_app:app",
        "--host", "127.0.0.1",
        "--port", "8000",
    ]
    env = os.environ.copy()
    env["GOOGLE_GENAI_USE_VERTEXAI"] = "False"
    env["PYTHONUNBUFFERED"] = "1"
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        env=env,
    )
    threading.Thread(target=_stream_output, args=(process.stdout, "SRV-OUT"), daemon=True).start()
    threading.Thread(target=_stream_output, args=(process.stderr, "SRV-ERR"), daemon=True).start()
    return process


def _wait_for_server(process, timeout=30):
    start = time.time()
    while time.time() - start < timeout:
        if process.poll() is not None:
            raise RuntimeError("Server exited before becoming ready.")
        try:
            r = requests.get(AGENT_CARD_URL, timeout=2)
            if r.status_code == 200:
                print("Server ready.", flush=True)
                return
        except requests.RequestException:
            pass
        time.sleep(1)
    process.terminate()
    raise TimeoutError("Server failed to start within timeout.")


@pytest.fixture(scope="module")
def server():
    """Start the FastAPI server for the duration of the test module."""
    proc = _start_server()
    try:
        _wait_for_server(proc)
        yield proc
    finally:
        proc.terminate()
        time.sleep(1)


def test_workflow_reaches_approval_interrupt(server):
    """
    Sends a two-turn conversation to student_mentor_agent and verifies
    that the hackcrib_workflow starts and reaches the human_approval_node
    interrupt (RequestInput).
    """
    user_id = "test-e2e-user"
    session_resp = requests.post(
        f"{BASE_URL}/apps/app/users/{user_id}/sessions",
        headers=HEADERS,
        json={"state": {}},
        timeout=10,
    )
    assert session_resp.status_code == 200, f"Session creation failed: {session_resp.text}"
    session_id = session_resp.json()["id"]

    # Turn 1: provide full hackathon context
    turn1 = (
        "I want to participate in a hackathon to build a remote collaboration platform "
        "for students. The problem is that remote teams can't sync easily. "
        "My team has 1 FastAPI developer and 2 React developers. We have 36 hours. "
        "Please generate a project plan."
    )
    data = {
        "app_name": "app",
        "user_id": user_id,
        "session_id": session_id,
        "new_message": {"role": "user", "parts": [{"text": turn1}]},
        "streaming": True,
    }
    r1 = requests.post(RUN_SSE_URL, headers=HEADERS, json=data, stream=True, timeout=180)
    assert r1.status_code == 200

    turn1_text = ""
    for line in r1.iter_lines():
        if line and line.decode("utf-8").startswith("data: "):
            event = json.loads(line.decode("utf-8")[6:])
            if "content" in event:
                for part in event["content"].get("parts", []):
                    if "text" in part:
                        turn1_text += part["text"]

    print(f"\n[Turn 1 response excerpt]: {turn1_text[:200]}", flush=True)

    # Turn 2: trigger planning tool
    turn2 = (
        "The hackathon theme is Student Productivity. Everything is ready. "
        "Please call start_project_planning to generate the project plan now."
    )
    data["new_message"]["parts"][0]["text"] = turn2
    r2 = requests.post(RUN_SSE_URL, headers=HEADERS, json=data, stream=True, timeout=300)
    assert r2.status_code == 200

    found_interrupt = False
    turn2_text = ""
    for line in r2.iter_lines():
        if not line:
            continue
        decoded = line.decode("utf-8")
        if decoded.startswith("data: "):
            event = json.loads(decoded[6:])
            if "content" in event:
                for part in event["content"].get("parts", []):
                    if "text" in part:
                        turn2_text += part["text"]
            # Check for human approval interrupt
            if event.get("interrupt_id") or "approve" in turn2_text.lower():
                found_interrupt = True

    print(f"\n[Turn 2 response excerpt]: {turn2_text[:400]}", flush=True)
    assert found_interrupt or "approve" in turn2_text.lower(), (
        "Expected human_approval_node interrupt or approval prompt in response."
    )
