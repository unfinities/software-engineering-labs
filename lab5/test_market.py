"""Run against a disposable process (default) or a fresh Docker volume (--image)."""
import argparse
import json
import os
import secrets
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

ROOT = Path(__file__).resolve().parent
rows = []
meta = {}


def check(value, label):
    if not value:
        raise AssertionError(label)


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


@contextmanager
def storage(image):
    if image:
        volume = docker("volume", "create", "market-" + secrets.token_hex(4))
        try:
            yield volume
        finally:
            docker("volume", "rm", volume)
    else:
        with TemporaryDirectory() as path:
            yield path


@contextmanager
def running(image, data):
    if image:
        cid = docker("run", "-d", "--pull=never", "-p", "127.0.0.1::8080",
                     "-e", "COURSE_BOOTSTRAP_TOKEN", "-v", data + ":/data", image)
        try:
            port = int(docker("port", cid, "8080/tcp").rsplit(":", 1)[-1])
            wait_ready(port)
            info = json.loads(docker("inspect", "--format", "{{json .State.Status}}", cid))
            meta.setdefault("runs", []).append(dict(container=cid[:12], state=info,
                                                    port=port, volume=data, image=image))
            print(image, cid[:12], info, port, data)
            yield port
        finally:
            docker("rm", "-f", cid)
    else:
        with subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--serve"],
                              cwd=ROOT / "code", env=dict(os.environ, MARKET_DATA=data),
                              stdout=subprocess.PIPE, text=True, stderr=subprocess.DEVNULL) as child:
            try:
                port = int(child.stdout.readline().strip())
                wait_ready(port)
                yield port
            finally:
                child.terminate()
                child.wait(timeout=10)


def wait_ready(port):
    for _ in range(100):
        try:
            if request(port, "GET", "/ready")[0] == 200:
                return
        except OSError:
            pass
        time.sleep(.1)
    raise RuntimeError("GET /v1/ready timeout")


def request(port, method, path, token="", body=None, media="application/json"):
    headers = {"Content-Type": media}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None and not isinstance(body, bytes):
        body = json.dumps(body, ensure_ascii=False).encode()
    conn = HTTPConnection("127.0.0.1", port, timeout=20)
    try:
        conn.request(method, "/v1" + path, body=body, headers=headers)
        res = conn.getresponse()
        data = res.read()
        if res.status == 204:
            check(not data, "204 must be empty")
        else:
            check(res.headers.get_content_type() == "application/json", path)
        obj = json.loads(data) if data else {}
        if res.status == 401:
            challenge = res.headers.get("WWW-Authenticate")
            check(challenge and (path == "/auth/login" or challenge == "Bearer"), path)
        return res.status, obj
    finally:
        conn.close()


def summary(obj):
    if not obj:
        return "空正文"
    if "code" in obj:
        return obj["code"]
    if "initialized" in obj:
        return "initialized=" + str(obj["initialized"]).lower()
    if "user" in obj:
        return summary(obj["user"])
    if "username" in obj:
        return "  ".join(obj[k] for k in ("id", "username", "displayName", "role", "status"))
    if "items" in obj:
        return ", ".join(map(summary, obj["items"])) or "[]"
    return obj["id"] + (" = " + str(obj["value"]) if "value" in obj else "")


def run(image):
    secret = secrets.token_urlsafe(32)
    os.environ["COURSE_BOOTSTRAP_TOKEN"] = secret
    admin = dict(username="lab_admin", password=secrets.token_urlsafe(18))
    buyer = dict(username="lab_member", password=secrets.token_urlsafe(18))

    def call(method, path, expected, token="", body=None, expect=None,
             media="application/json", label=""):
        status, obj = request(port, method, path, token, body, media)
        op = method + " /v1" + path
        detail = summary(obj)
        check(status == expected, f"{op} expected {expected}, got {status} {detail}")
        if isinstance(expect, str):
            check(obj.get("code") == expect, op + " " + detail)
        elif expect is not None:
            check(obj == expect, op + " response mismatch")
        rows.append(dict(group=group, op=op, label=label, expected=expected, actual=status,
                         detail=detail, code=expect if isinstance(expect, str) else ""))
        print(f"PASS {expected} {op} {label} {detail}")
        return obj

    def login(creds, expected):
        session = call("POST", "/auth/login", 200, body=creds)
        check(session["user"] == expected and session["tokenType"] == "Bearer", "login identity")
        return session["accessToken"]

    def same_time(path, token, body, conflict):
        barrier = Barrier(2)

        def send(_):
            barrier.wait()
            return request(port, "POST", path, token, body)

        with ThreadPoolExecutor(2) as pool:
            pair = sorted(pool.map(send, range(2)), key=lambda response: response[0])
        check([r[0] for r in pair] == [201, 409] and pair[1][1]["code"] == conflict, path)
        print("PASS parallel", path, 201, 409, conflict)
        rows.append(dict(group="parallel", op="POST /v1" + path, expected="201 + 409",
                         actual="201 + 409", detail=conflict, label="并发", code=""))
        return pair[0][1]

    ready = dict(ready=True, project="market", initialized=False, contract="common-v1")
    with storage(image) as data:
        with running(image, data) as port:
            group = "init"
            meta["ready"] = call("GET", "/ready", 200, expect=ready)
            group = "extra"
            call("POST", "/accounts", 409, body=buyer, expect="NOT_INITIALIZED")
            for token in ("", secrets.token_urlsafe(32)):
                call("POST", "/bootstrap", 401, token, b"{", "UNAUTHENTICATED")
            call("POST", "/bootstrap", 422, secret, dict(admin, role="admin"), "INVALID_REQUEST")
            group = "init"
            root = call("POST", "/bootstrap", 201, secret, admin)
            check(root == dict(id=root["id"], username=admin["username"], role="admin",
                               displayName="课程业务管理员", status="active"), "bootstrap identity")
            ready["initialized"] = True
            call("GET", "/ready", 200, expect=ready)
            a = login(admin, root)
            call("GET", "/me", 200, a, expect=root)
            group = "buyer"
            user = call("POST", "/accounts", 201, body=buyer)
            check(user == dict(id=user["id"], username=buyer["username"], role="buyer",
                               displayName=buyer["username"], status="active"), "registration")
            call("POST", "/accounts", 409, body=buyer, expect="USERNAME_TAKEN")
            b = login(buyer, user)
            call("GET", "/accounts", 403, b, expect="FORBIDDEN")
            call("POST", "/auth/logout", 204, b)
            call("GET", "/me", 401, b, expect="UNAUTHENTICATED")

            group = "items"
            x, y = [call("POST", "/item", 201, a, {"value": 990}, label="管理员 990")["id"]
                    for _ in range(2)]
            check(x != y, "distinct IDs")
            group = "extra"
            b = login(buyer, user)
            group = "items"
            px, py = "/item?id=" + x, "/item?id=" + y
            records = call("GET", "/item", 200, b, label="买家")["items"]
            check(len(records) == 2 and {r["id"] for r in records} == {x, y}
                  and all(r["value"] == 990 for r in records), "list")
            call("PATCH", px, 403, b, {"value": 1200}, "FORBIDDEN", label="买家 1200")
            call("GET", px, 200, b, expect=dict(id=x, value=990), label="买家")
            updated = dict(id=x, value=1200)
            call("PATCH", px, 200, a, {"value": 1200}, updated, label="管理员 1200")
            call("GET", px, 200, b, expect=updated, label="买家")
            call("DELETE", py, 204, a, label="管理员")
            call("GET", py, 404, b, expect="NOT_FOUND", label="买家")
            call("GET", "/item", 200, b, expect={"items": [updated]}, label="买家")

        with running(image, data) as port:
            group = "restart"
            call("GET", "/ready", 200, expect=ready)
            call("POST", "/bootstrap", 409, secret, admin, "ALREADY_INITIALIZED")
            a = login(admin, root)
            b = login(buyer, user)
            call("GET", "/item", 200, b, expect={"items": [updated]})
            call("GET", py, 404, a, expect="NOT_FOUND")
            group = "extra"
            call("GET", "/me", 401, secret, expect="UNAUTHENTICATED")
            call("PATCH", "/item", 401, "", b"{", "UNAUTHENTICATED")
            call("PATCH", "/item", 403, b, b"{", "FORBIDDEN")
            call("DELETE", px, 403, b, expect="FORBIDDEN")
            call("POST", "/item", 403, b, {}, "FORBIDDEN")
            call("POST", "/item", 422, a, {}, "INVALID_REQUEST")
            call("POST", "/item", 422, a, {"value": False}, "INVALID_REQUEST")
            call("PATCH", py, 404, a, {"value": 999}, "NOT_FOUND")
            call("DELETE", py, 404, a, expect="NOT_FOUND")
            for path in ("/item?id=", px + "&id=" + x, "/item?id=!", "/item?other=1"):
                call("GET", path, 422, a, expect="INVALID_REQUEST")
            call("POST", px, 422, a, {"value": 1}, "INVALID_REQUEST")
            call("DELETE", "/item", 422, a, expect="INVALID_REQUEST")
            for raw in (b"{", b'{"value":1,"value":2}', b'{"value":NaN}'):
                call("PATCH", px, 400, a, raw, "INVALID_JSON")
            call("PATCH", px, 415, a, {}, "UNSUPPORTED_MEDIA_TYPE", "text/plain")
            for bad in (True, False, None, "990", -1, 1000001, 9.9, [], {}):
                call("PATCH", px, 422, a, {"value": bad}, "INVALID_REQUEST")
            for bad in ({}, {"value": 1, "title": "x"}, b'{"value":1.00000000000000001}'):
                call("PATCH", px, 422, a, bad, "INVALID_REQUEST")
            call("GET", px, 200, b, expect=updated)
            for value in (0, 990.0, 1000000):
                call("PATCH", px, 200, a, {"value": value}, dict(id=x, value=int(value)))
            z = call("POST", "/item", 201, a, {"value": 0})["id"]
            check(z not in (x, y), "ID reuse")
            for fields in (dict(role="admin"), dict(status="active"), dict(username="Abc"),
                           dict(password="短" * 7), dict(password="长" * 129),
                           dict(displayName="   "), dict(displayName="\n"), dict(displayName="明"*81)):
                call("POST", "/accounts", 422, body=dict(buyer, **fields), expect="INVALID_REQUEST")
            same_time("/accounts", "", dict(buyer, username="racer", password="月"*8,
                                            displayName="明"*80), "USERNAME_TAKEN")
            listing = call("GET", "/accounts", 200, a)["items"]
            check(listing == sorted(listing, key=lambda r: r["id"]), "account order")
            access = "/accounts/" + user["id"] + "/access"
            change = dict(role="admin", status="active")
            call("PUT", access, 403, b, {}, "FORBIDDEN")
            call("PUT", "/accounts/" + root["id"] + "/access", 403, a, b"{", "FORBIDDEN")
            call("PUT", access, 422, a, dict(change, role="other"), "INVALID_REQUEST")
            call("PUT", "/accounts/missing/access", 404, a, change, "NOT_FOUND")
            call("PUT", access, 200, a, dict(change, role="buyer"), user)
            other = login(buyer, user)
            check(other != b, "independent tokens")
            call("POST", "/auth/logout", 204, other)
            call("POST", "/auth/logout", 401, other, expect="UNAUTHENTICATED")
            call("GET", "/me", 200, b, expect=user)
            second = login(buyer, user)
            elevated = call("PUT", access, 200, a, change, dict(user, role="admin"))
            for old in (b, second):
                call("GET", "/me", 401, old, expect="UNAUTHENTICATED")
            promoted = login(buyer, elevated)
            for uid in (root["id"], user["id"]):
                call("PUT", f"/accounts/{uid}/access", 403, promoted, change, "FORBIDDEN")
            call("PUT", access, 200, a, dict(change, status="disabled"), dict(elevated, status="disabled"))
            call("POST", "/auth/login", 401, body=buyer, expect="INVALID_CREDENTIALS")
            call("POST", "/accounts", 409, body=buyer, expect="USERNAME_TAKEN")
            call("PUT", access, 200, a, change, elevated)
            call("GET", "/me", 401, promoted, expect="UNAUTHENTICATED")

    with storage(image) as blank, running(image, blank) as port:
        winner = same_time("/bootstrap", secret, admin, "ALREADY_INITIALIZED")
        check(call("GET", "/ready", 200, expect=ready)["initialized"], "atomic bootstrap")
        login(admin, winner)
    print(f"PASS {len(rows)} checks including restart and concurrent requests")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", help="test this local Docker image instead of a child process")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--serve", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.serve:
        sys.path.insert(0, str(ROOT / "code"))
        from app import main

        with main.make_server("127.0.0.1", 0) as server:
            print(server.server_port, flush=True)
            server.serve_forever()
    else:
        run(args.image)
        if args.report:
            args.report.write_text(json.dumps(dict(meta=meta, checks=rows),
                                            ensure_ascii=False, indent=2), encoding="utf-8")
