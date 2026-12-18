"""HTTP adapter for the common-v1 market contract."""
import json
import os
import re
import secrets
import sqlite3
from contextlib import closing
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from .market import Market, Problem, require

STATUS = {
    "INVALID_JSON": 400, "INVALID_CREDENTIALS": 401, "UNAUTHENTICATED": 401,
    "FORBIDDEN": 403, "NOT_FOUND": 404, "NOT_INITIALIZED": 409,
    "ALREADY_INITIALIZED": 409, "USERNAME_TAKEN": 409,
    "UNSUPPORTED_MEDIA_TYPE": 415, "INVALID_REQUEST": 422, "NOT_READY": 503,
}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
BOOTSTRAP = os.getenv("COURSE_BOOTSTRAP_TOKEN", "")
DATABASE = Path(os.getenv("MARKET_DATA", "/data")) / "market.sqlite3"


def unique_object(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("duplicate key")
    return dict(pairs)


def invalid_constant(_):
    raise ValueError("not a JSON number")


def parse_body(headers, raw):
    require(raw is not None, "正文过长或长度无效")
    require(headers.get_content_type() == "application/json"
            and headers.get_content_charset("utf-8") in ("utf-8", "utf8"),
            "请提交 UTF-8 JSON", "UNSUPPORTED_MEDIA_TYPE")
    try:
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                         parse_int=Decimal, parse_float=Decimal, parse_constant=invalid_constant)
        # Reject unpaired UTF-16 surrogates decoded from JSON escapes.
        if isinstance(obj, dict):
            for value in obj.values():
                if isinstance(value, str):
                    value.encode("utf-8")
        return obj
    except (ValueError, RecursionError, InvalidOperation):
        raise Problem("INVALID_JSON", "JSON 格式错误或字段重复") from None


def item_id(query, method):
    params = parse_qsl(query, keep_blank_values=True)
    if not params and method in ("GET", "POST"):
        return None
    require(method != "POST" and len(params) == 1 and params[0][0] == "id"
            and ID.fullmatch(params[0][1]), "请检查商品 id 和查询参数")
    return params[0][1]


def dispatch(market, method, target, headers, raw):
    url = urlsplit(target)
    path = url.path
    operation = method, path
    auth = re.fullmatch(r"Bearer +(\S+)", headers.get("Authorization", ""), re.I)
    token = auth[1] if auth and len(headers.get_all("Authorization")) == 1 else ""

    def body():
        return parse_body(headers, raw)

    if operation == ("GET", "/v1/ready"):
        return 200, dict(ready=True, contract="common-v1", project="market",
                         initialized=bool(market.initial_admin()))
    if operation == ("POST", "/v1/bootstrap"):
        require(BOOTSTRAP and secrets.compare_digest(token.encode(), BOOTSTRAP.encode()),
                "需要初始化令牌", "UNAUTHENTICATED")
        return 201, market.register(body(), initial=True)
    if operation == ("POST", "/v1/accounts"):
        return 201, market.register(body())
    if operation == ("POST", "/v1/auth/login"):
        return 200, market.login(body())
    if operation == ("GET", "/v1/me"):
        return 200, market.actor(token)
    if operation == ("POST", "/v1/auth/logout"):
        market.actor(token)
        market.logout(token)
        return 204, None
    if operation == ("GET", "/v1/accounts"):
        market.actor(token, admin=True)
        return 200, {"items": market.accounts()}
    access = re.fullmatch(r"/v1/accounts/([^/]*)/access", path)
    if method == "PUT" and access:
        actor = market.actor(token, admin=True)
        uid = unquote(access[1])
        require(ID.fullmatch(uid))
        market.authorize_target(actor, uid)
        return 200, market.change_access(uid, body())
    if path == "/v1/item" and method in ("GET", "POST", "PATCH", "DELETE"):
        actor = market.actor(token, admin=method != "GET")
        iid = item_id(url.query, method)
        if method == "POST":
            return 201, market.add_item(actor, body())
        if method == "GET":
            return 200, market.item(iid) if iid else {"items": market.items()}
        if method == "PATCH":
            return 200, market.change_price(iid, body())
        market.delete_item(iid)
        return 204, None
    raise Problem("NOT_FOUND", "路径不存在")


def connect():
    db = sqlite3.connect(DATABASE, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


class Handler(BaseHTTPRequestHandler):
    def serve(self):
        try:
            length = self.headers.get("Content-Length", "0")
            valid = re.fullmatch(r"[0-9]{1,7}", length) and int(length) <= 1048576
            raw = self.rfile.read(int(length)) if valid else None
            with closing(connect()) as db, db:
                # Writers serialize the authorization check and the mutation.
                db.execute("BEGIN" if self.command == "GET" else "BEGIN IMMEDIATE")
                status, result = dispatch(Market(db), self.command, self.path, self.headers, raw)
        except Problem as error:
            status = STATUS[error.code]
            result = {"code": error.code, "message": error.message}
        except sqlite3.Error:
            status, result = 503, {"code": "NOT_READY", "message": "存储暂不可用"}

        data = b"" if status == 204 else json.dumps(result, ensure_ascii=False).encode()
        self.send_response(status)
        if status == 401:
            self.send_header("WWW-Authenticate", "CourseLogin" if
                             result["code"] == "INVALID_CREDENTIALS" else "Bearer")
        if data:
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = serve


def make_server(host="0.0.0.0", port=8080):
    DATABASE.parent.mkdir(exist_ok=True, parents=True)
    with closing(connect()) as db:
        db.executescript(Path(__file__).with_name("schema.sql").read_text("utf-8"))
    return ThreadingHTTPServer((host, port), Handler)


def main():
    with make_server() as server:
        print(f"Campus Market listening on 0.0.0.0:8080 | {DATABASE}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
