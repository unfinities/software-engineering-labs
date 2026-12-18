"""Campus Market service. Each operation runs in the caller's SQLite transaction."""
import hashlib
import re
import secrets
import time
from decimal import Decimal

PUBLIC = "id,username,displayName,role,status"
ITEM = "id,price_fen AS value"


class Problem(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message
        super().__init__(message)


def require(ok, message="参数不符合约定", code="INVALID_REQUEST"):
    if not ok:
        raise Problem(code, message)


def check_fields(body, mandatory, optional=()):
    require(isinstance(body, dict), "正文须为对象")
    require(set(mandatory) <= body.keys() <= set(mandatory).union(optional),
            "请检查必填字段或移除未声明字段")


def credentials(body, register=False):
    check_fields(body, ("username", "password"), ("displayName",) if register else ())
    name, password = body["username"], body["password"]
    require(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{2,31}", name),
            "用户名格式错误")
    require(isinstance(password, str) and 8 <= len(password) <= 128, "密码长度应为 8 至 128")
    return name, password


def price(body):
    check_fields(body, ("value",))
    value = body["value"]
    require(type(value) in (int, Decimal) and 0 <= value <= 1_000_000
            and value == int(value), "商品标价须为 0 至 1000000 的整数，单位为分")
    return int(value)


def derive(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def digest(token):
    return hashlib.sha256(token.encode()).digest()


class Market:
    def __init__(self, db):
        self.db = db

    def next_id(self, kind):
        row = self.db.execute(
            "INSERT INTO counters VALUES(?,1) ON CONFLICT(kind) DO UPDATE "
            "SET last_id=last_id+1 RETURNING last_id", (kind,)).fetchone()
        return kind + str(row[0])

    def initial_admin(self):
        row = self.db.execute("SELECT initial_admin FROM installation").fetchone()
        return row[0] if row else None

    def account(self, uid):
        row = self.db.execute(f"SELECT {PUBLIC} FROM users WHERE id=?", (uid,)).fetchone()
        require(row, "账号不存在", "NOT_FOUND")
        return dict(row)

    def register(self, body, initial=False):
        name, password = credentials(body, register=not initial)
        if initial:
            require(not self.initial_admin() and not self.db.execute("SELECT 1 FROM users").fetchone(),
                    "已初始化", "ALREADY_INITIALIZED")
            display, role = "课程业务管理员", "admin"
        else:
            require(self.initial_admin(), "请先初始化", "NOT_INITIALIZED")
            display, role = body.get("displayName", name), "buyer"
            require(isinstance(display, str) and 1 <= len(display) <= 80 and display.strip(" ")
                    and not re.search(r"[\x00-\x1f\x7f]", display), "显示名格式错误")
        require(not self.db.execute("SELECT 1 FROM users WHERE username=?", (name,)).fetchone(),
                "用户名已被占用", "USERNAME_TAKEN")
        uid, salt = self.next_id("U"), secrets.token_bytes(16)
        self.db.execute("INSERT INTO users VALUES(?,?,?,?,?,?,'active')",
                        (uid, name, salt, derive(password, salt), display, role))
        if initial:
            self.db.execute("INSERT INTO installation VALUES(1,?)", (uid,))
        return self.account(uid)

    def login(self, body):
        name, password = credentials(body)
        user = self.db.execute("SELECT * FROM users WHERE username=?", (name,)).fetchone()
        require(user and user["status"] == "active" and secrets.compare_digest(
            derive(password, user["salt"]), user["password_hash"]),
            "账号或密码不正确，或账号已停用", "INVALID_CREDENTIALS")
        token = secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO sessions VALUES(?,?)", (digest(token), user["id"]))
        return dict(accessToken=token, tokenType="Bearer", user=self.account(user["id"]))

    def actor(self, token, admin=False):
        row = self.db.execute(f"SELECT {PUBLIC} FROM users JOIN sessions ON id=user_id "
                              "WHERE digest=? AND status='active'", (digest(token),)).fetchone()
        require(row, "请登录", "UNAUTHENTICATED")
        require(not admin or row["role"] == "admin", "仅管理员可操作", "FORBIDDEN")
        return dict(row)

    def logout(self, token):
        self.db.execute("DELETE FROM sessions WHERE digest=?", (digest(token),))

    def accounts(self):
        return [dict(row) for row in self.db.execute(f"SELECT {PUBLIC} FROM users ORDER BY id")]

    def authorize_target(self, actor, uid):
        require(uid not in (actor["id"], self.initial_admin()), "不能修改此账号", "FORBIDDEN")

    def change_access(self, uid, body):
        check_fields(body, ("role", "status"))
        role, status = body["role"], body["status"]
        require(role in ("admin", "buyer") and status in ("active", "disabled"))
        user = self.account(uid)
        if (user["role"], user["status"]) != (role, status):
            self.db.execute("UPDATE users SET role=?,status=? WHERE id=?", (role, status, uid))
            self.db.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        return self.account(uid)

    def add_item(self, actor, body):
        amount = price(body)
        iid = self.next_id("I")
        # Keep the original ApplyItem draft insert and the authenticated seller binding.
        fields = ("校园闲置 " + iid, "其他", "校内当面交易", "二手", "校内")
        self.db.execute(
            "INSERT INTO items(id,seller_id,title,category,description,quality,location,"
            "price_fen,status,created_at) VALUES(?,?,?,?,?,?,?,?,'draft',?)",
            (iid, actor["id"], *fields, amount, int(time.time())))
        return {"id": iid}

    def items(self):
        return [dict(row) for row in self.db.execute(f"SELECT {ITEM} FROM items ORDER BY id")]

    def item(self, iid):
        row = self.db.execute(f"SELECT {ITEM} FROM items WHERE id=?", (iid,)).fetchone()
        require(row, "商品不存在", "NOT_FOUND")
        return dict(row)

    def change_price(self, iid, body):
        amount = price(body)
        self.item(iid)
        self.db.execute("UPDATE items SET price_fen=?,version=version+1 WHERE id=?", (amount, iid))
        return self.item(iid)

    def delete_item(self, iid):
        result = self.db.execute("DELETE FROM items WHERE id=?", (iid,))
        require(result.rowcount == 1, "商品不存在", "NOT_FOUND")
