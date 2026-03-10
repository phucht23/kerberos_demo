import os
import time
from tkinter import *
from tkinter import messagebox
from datetime import datetime
from kerberos_demo import KDC, Server

USER_FILE = "users.txt"
ALERT_FILE = "alerts.txt"

FAILED_ATTEMPTS = {}
LOCK_INFO = {}

# ====================== HÀM PHỤ ======================
def load_users():
    users = {}
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r", encoding="utf-8") as f:
            current_user = None
            for line in f:
                if line.startswith("- Tài khoản"):
                    current_user = line.strip().split(":")[1].strip()
                elif line.strip().startswith("Mật khẩu") and current_user:
                    pwd = line.strip().split(":")[1].strip()
                    users[current_user] = pwd
    return users

def save_user(username, password):
    with open(USER_FILE, "a", encoding="utf-8") as f:
        f.write(f"- Tài khoản : {username}\n")
        f.write(f"  Mật khẩu  : {password}\n")
        f.write("----------------------------------------\n")

def log_login(username):
    now = datetime.now().strftime("%I:%M %p  %d/%m/%Y")
    with open(USER_FILE, "a", encoding="utf-8") as f:
        f.write(f"  Lần đăng nhập lúc {now}\n")

# ====================== ALERT ======================
def write_alert(username, message):
    now = datetime.now().strftime("%I:%M %p  %d/%m/%Y")
    with open(ALERT_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{now}] {username}: {message}\n")

def get_alerts_for_user(username):
    """Lấy cảnh báo của user hiện tại khi đăng nhập"""
    if not os.path.exists(ALERT_FILE):
        return []
    alerts = []
    with open(ALERT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if f"{username}:" in line:  # Lọc chỉ cảnh báo của user hiện tại
                alerts.append(line.strip())
    return alerts

def clear_alerts_for_user(username):
    """Xóa các cảnh báo của user sau khi đã xem"""
    if not os.path.exists(ALERT_FILE):
        return
    kept = []
    with open(ALERT_FILE, "r", encoding="utf-8") as f:
        for line in f:
            if f"{username}:" not in line:
                kept.append(line)
    with open(ALERT_FILE, "w", encoding="utf-8") as f:
        f.writelines(kept)

def show_all_alerts():
    """Hiển thị tất cả cảnh báo của người dùng trong hệ thống"""
    if not os.path.exists(ALERT_FILE):
        messagebox.showinfo("Lịch sử cảnh báo", "Chưa có cảnh báo nào được ghi nhận.")
        return
    with open(ALERT_FILE, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if not content:
        messagebox.showinfo("Lịch sử cảnh báo", "Chưa có cảnh báo nào được ghi nhận.")
    else:
        top = Toplevel(root)
        top.title("📜 Lịch sử cảnh báo")
        text = Text(top, wrap=WORD, bg="#1e1e1e", fg="white")
        text.insert(END, content)
        text.pack(fill=BOTH, expand=True)
        Button(top, text="Đóng", command=top.destroy, bg="lightgray").pack(pady=5)

# ====================== GIAO DIỆN KHÓA ======================
def enter_lock_state(seconds, message=""):
    """Ẩn toàn bộ giao diện và hiển thị bộ đếm lớn"""
    controls_frame.pack_forget()
    countdown_big_frame.pack(pady=40)
    countdown_label_big.config(text=f"{message}\n⏳ {int(seconds)}s")
    root.after(1000, lambda: update_countdown(seconds - 1, message))

def update_countdown(remaining, message):
    """Cập nhật đếm ngược"""
    if remaining > 0:
        countdown_label_big.config(text=f"{message}\n⏳ {int(remaining)}s")
        root.after(1000, lambda: update_countdown(remaining - 1, message))
    else:
        countdown_big_frame.pack_forget()
        controls_frame.pack(pady=10)

def reset_to_login():
    """Thoát khỏi trạng thái vô hiệu hóa và quay lại màn hình đăng nhập"""
    for widget in countdown_big_frame.winfo_children():
        widget.destroy()
    countdown_big_frame.pack_forget()
    controls_frame.pack(pady=10)
    attempt_label.config(text="")

# ====================== CƠ CHẾ KHÓA ======================
def update_attempt_label(username):
    """Cập nhật số lần sai mật khẩu"""
    count = FAILED_ATTEMPTS.get(username, 0)
    if count == 0:
        attempt_label.config(text="")
    elif count < 5:
        attempt_label.config(text=f"Số lần nhập sai hiện tại: {count}/5", fg="orange")
    else:
        attempt_label.config(text=f"Số lần nhập sai hiện tại: 5/5 (Đã bị khóa)", fg="red")

def record_failed_attempt(username):
    """Cơ chế khóa tài khoản sau các lần sai"""
    FAILED_ATTEMPTS[username] = FAILED_ATTEMPTS.get(username, 0) + 1
    count = FAILED_ATTEMPTS[username]
    update_attempt_label(username)

    # 1–2: cảnh báo
    if count <= 2:
        msg = f"Bạn đã nhập sai {count} lần. Cẩn thận, nếu tiếp tục sai tài khoản sẽ bị khóa."
        messagebox.showwarning("Cảnh báo", msg)
        write_alert(username, f"Nhập sai mật khẩu {count} lần (cảnh báo).")
        return

    # 3: khóa 30s
    elif count == 3:
        duration = 30
        LOCK_INFO[username] = (time.time() + duration, 3)
        write_alert(username, "Tài khoản bị khóa 30 giây do sai mật khẩu 3 lần.")
        messagebox.showwarning("Khóa 30 giây", f"Tài khoản '{username}' bị khóa 30 giây.")
        enter_lock_state(duration, "🔒 Tài khoản bị khóa 30 giây")
        return

    # 4: khóa 1 phút
    elif count == 4:
        duration = 60
        LOCK_INFO[username] = (time.time() + duration, 4)
        write_alert(username, "Tài khoản bị khóa 1 phút do sai mật khẩu 4 lần.")
        messagebox.showwarning("Khóa 1 phút", f"Tài khoản '{username}' bị khóa 1 phút.")
        enter_lock_state(duration, "🔒 Tài khoản bị khóa 1 phút")
        return

    # 5: khóa vĩnh viễn
    elif count >= 5:
        LOCK_INFO[username] = (float('inf'), 5)
        write_alert(username, "Tài khoản bị vô hiệu hóa vĩnh viễn do sai mật khẩu 5 lần.")
        messagebox.showerror("Vô hiệu hóa", f"Tài khoản '{username}' đã bị vô hiệu hóa.")

        controls_frame.pack_forget()
        countdown_big_frame.pack(pady=40)
        Label(countdown_big_frame, text="❌ Tài khoản bị vô hiệu hóa vĩnh viễn", fg="red",
              font=("Arial", 18, "bold")).pack()
        Button(countdown_big_frame, text="🔄 Đăng nhập tài khoản khác",
               command=reset_to_login, bg="lightgray", font=("Arial", 10, "bold")).pack(pady=10)
        attempt_label.config(text=f"Số lần nhập sai hiện tại: 5/5 (Đã bị khóa)", fg="red")
        return

def is_locked(username):
    """Kiểm tra trạng thái khóa tài khoản"""
    if username in LOCK_INFO:
        unlock_time, stage = LOCK_INFO[username]
        if stage == 5:
            messagebox.showerror("Vô hiệu hóa", f"Tài khoản '{username}' đã bị khóa vĩnh viễn.")
            return True
        if time.time() < unlock_time:
            remaining = int(unlock_time - time.time())
            messagebox.showwarning("Tài khoản bị khóa", f"Tài khoản đang bị khóa {remaining}s.")
            enter_lock_state(remaining, "🔒 Tài khoản đang bị khóa")
            return True
    return False

# ====================== ĐĂNG NHẬP ======================
def login_action(event=None):
    user = username_entry.get().strip()
    pwd = password_entry.get().strip()
    text_log.delete("1.0", END)

    users = load_users()
    if not user:
        messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập username.")
        return

    if is_locked(user):
        return

    if user not in users:
        answer = messagebox.askyesno("Tài khoản không tồn tại", "Chưa có tài khoản, bạn có muốn đăng ký không?")
        if answer:
            show_register()
        return

    if users[user] != pwd:
        record_failed_attempt(user)
        password_entry.delete(0, END)
        return

    text_log.insert(END, "🔐 ĐANG ĐĂNG NHẬP...\n")
    root.update()
    time.sleep(0.8)
    kdc = KDC()
    server = Server("FileServer", kdc)
    tgt, _ = kdc.authenticate(user, pwd)
    st, _ = kdc.issue_service_ticket(user, tgt, server.name)
    ok = server.verify_ticket(st)
    if ok:
        text_log.insert(END, "✅ ĐÃ ĐĂNG NHẬP THÀNH CÔNG!\n")
        log_login(user)
        FAILED_ATTEMPTS[user] = 0

        # Lấy và hiển thị chỉ cảnh báo của user đang đăng nhập
        alerts = get_alerts_for_user(user)
        if alerts:
            alert_text = "\n".join(alerts)
            messagebox.showinfo(
                "Cảnh báo bảo mật",
                f"Phát hiện sự kiện liên quan đến tài khoản của bạn:\n\n{alert_text}"
            )
            clear_alerts_for_user(user)
        else:
            messagebox.showinfo("Cảnh báo bảo mật", "Không có cảnh báo nào mới.")
    else:
        text_log.insert(END, "⚠️ Lỗi xác thực vé dịch vụ!\n")

# ====================== ĐĂNG KÝ ======================
def show_login():
    register_frame.pack_forget()
    controls_frame.pack(pady=10)

def show_register():
    controls_frame.pack_forget()
    register_frame.pack(pady=10)

def register_action(event=None):
    new_user = reg_username.get().strip()
    new_pwd = reg_password.get().strip()
    confirm_pwd = reg_confirm.get().strip()

    if not new_user or not new_pwd:
        messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin.")
        return
    if new_pwd != confirm_pwd:
        messagebox.showerror("Lỗi", "Mật khẩu xác nhận không khớp.")
        return

    users = load_users()
    if new_user in users:
        messagebox.showwarning("Thông báo", "Tên người dùng đã tồn tại.")
        return

    save_user(new_user, new_pwd)
    messagebox.showinfo("Thành công", "Đăng ký thành công! Quay lại đăng nhập.")
    show_login()

# ====================== GIAO DIỆN ======================
root = Tk()
root.title("Kerberos Authentication Demo")
root.geometry("600x500")

controls_frame = Frame(root)
Label(controls_frame, text="Đăng nhập hệ thống Kerberos", font=("Arial", 14, "bold")).pack(pady=10)

Label(controls_frame, text="Username:").pack()
username_entry = Entry(controls_frame, width=40)
username_entry.pack(pady=2)

Label(controls_frame, text="Password:").pack()
password_entry = Entry(controls_frame, show="*", width=40)
password_entry.pack(pady=2)

attempt_label = Label(controls_frame, text="", font=("Arial", 10, "italic"), fg="orange")
attempt_label.pack(pady=2)

Button(controls_frame, text="Đăng nhập", command=login_action, bg="lightblue").pack(pady=5)
Button(controls_frame, text="Đăng ký", command=show_register, bg="lightgreen").pack(pady=3)
Button(controls_frame, text="🔍 Xem lịch sử cảnh báo", command=show_all_alerts, bg="lightyellow").pack(pady=5)

text_log = Text(root, height=10, width=72, bg="#1e1e1e", fg="white")
text_log.pack(fill=BOTH, expand=False, pady=8)

countdown_big_frame = Frame(root)
countdown_label_big = Label(countdown_big_frame, text="", fg="red", font=("Arial", 18, "bold"))
countdown_label_big.pack()

register_frame = Frame(root)
Label(register_frame, text="Đăng ký tài khoản mới", font=("Arial", 14, "bold")).pack(pady=10)
Label(register_frame, text="Username:").pack()
reg_username = Entry(register_frame, width=40)
reg_username.pack()
Label(register_frame, text="Password:").pack()
reg_password = Entry(register_frame, show="*", width=40)
reg_password.pack()
Label(register_frame, text="Xác nhận mật khẩu:").pack()
reg_confirm = Entry(register_frame, show="*", width=40)
reg_confirm.pack()
Button(register_frame, text="Đăng ký", command=register_action, bg="lightgreen").pack(pady=5)
Button(register_frame, text="Quay lại đăng nhập", command=show_login, fg="blue").pack()

username_entry.bind("<Return>", lambda e: password_entry.focus())
password_entry.bind("<Return>", login_action)
reg_username.bind("<Return>", lambda e: reg_password.focus())
reg_password.bind("<Return>", lambda e: reg_confirm.focus())
reg_confirm.bind("<Return>", register_action)

controls_frame.pack(pady=10)
root.mainloop()
