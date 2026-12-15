"""Tạo hoặc đặt lại mật khẩu tài khoản quản trị (chủ web).

Đặt cạnh app.py / app1.py rồi chạy:   python cap_quan_tri.py
Sau khi xong, trên PythonAnywhere không cần Reload: web đọc mật khẩu mới từ chat.db ngay.
"""
import getpass, importlib, secrets, sqlite3, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# Chấp nhận app.py hoặc app1.py (giống setup_web.py)
for mod in ("app1", "app"):
    if (HERE / f"{mod}.py").exists():
        app = importlib.import_module(mod)
        break
else:
    sys.exit("Không thấy app.py hoặc app1.py cạnh tệp này.")

# Đúng tài khoản mà web coi là chủ web: OWNER, hoặc người đăng ký đầu tiên nếu OWNER để trống
name = app.owner_name() or "QuanX"
if not app.NAME_OK.fullmatch(name):
    sys.exit(f"Tên quản trị '{name}' không hợp lệ (2-20 ký tự: chữ, số, _ . -). Sửa OWNER trong {app.__name__}.py.")
exists = bool(app.query("SELECT 1 FROM users WHERE name=?", (name,)))
print("Tài khoản quản trị:", name, "" if exists else "(chưa có, sẽ được tạo mới)")

pw = getpass.getpass("Mật khẩu mới (từ 8 ký tự, có chữ và số, không hiện khi gõ): ")
problem = app.strong_pw(pw, name)
if problem:
    sys.exit("Chưa đổi gì. " + problem)
if getpass.getpass("Nhập lại mật khẩu mới: ") != pw:
    sys.exit("Chưa đổi gì. Hai lần nhập không giống nhau.")

salt = secrets.token_bytes(16)
prefix = "login:" + name + ":"
con = sqlite3.connect(app.DB, timeout=10)
try:
    with con:   # làm tất cả trong một giao dịch: lỗi giữa chừng thì không đổi gì
        con.execute("INSERT OR IGNORE INTO users(name) VALUES(?)", (name,))
        con.execute("UPDATE users SET salt=?,hash=?,iters=?,blocked=0 WHERE name=?",
                    (salt, app.hash_pw(pw, salt), app.PW_ITERS, name))
        con.execute("DELETE FROM sessions WHERE name=?", (name,))         # đăng xuất mọi thiết bị cũ
        con.execute("DELETE FROM resets WHERE name=?", (name,))           # hủy mã cấp lại còn treo
        con.execute("DELETE FROM reset_requests WHERE name=?", (name,))   # xóa yêu cầu "quên mật khẩu"
        con.execute("DELETE FROM fails WHERE key=? OR key=? OR substr(key,1,?)=?",   # mở khóa nếu nhập sai nhiều
                    ("name:" + name, "pw:" + name, len(prefix), prefix))
finally:
    con.close()

print("Xong! Đăng nhập tại /nhantin bằng tên", name)
