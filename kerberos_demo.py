# kerberos_demo.py
# Mô phỏng hệ thống xác thực Kerberos (Client - KDC(AS+TGS) - Server)
# Chạy: python kerberos_demo.py

import time
import random
import secrets
from datetime import datetime, timedelta
from colorama import init, Fore, Style

init(autoreset=True)


def info(msg): print(Fore.CYAN + "[INFO] " + msg)
def success(msg): print(Fore.GREEN + "[OK] " + msg)
def warn(msg): print(Fore.YELLOW + "[WARN] " + msg)
def error(msg): print(Fore.RED + "[ERROR] " + msg)

# =========================
# LỚP KDC (AS + TGS)
# =========================
class KDC:
    def __init__(self):
        self.tgt_store = {}
        self.service_tickets = {}

    def authenticate(self, username, password):
        info("KDC-AS nhận yêu cầu xác thực...")
        time.sleep(0.8)

        # Ở bản GUI, người dùng đã xác thực ở bước đăng nhập rồi,
        # nên KDC coi như xác thực hợp lệ và cấp Ticket luôn.
        tgt = "TGT-" + secrets.token_hex(4)
        exp = datetime.utcnow() + timedelta(seconds=30)
        self.tgt_store[username] = {"tgt": tgt, "expires": exp}
        success(f"AS: Cấp Ticket Granting Ticket {tgt} (hết hạn {exp} UTC)")
        return tgt, exp

    def issue_service_ticket(self, username, tgt, service_name):
        info("KDC-TGS xử lý yêu cầu cấp Service Ticket...")
        time.sleep(0.8)
        rec = self.tgt_store.get(username)
        if not rec:
            error("TGS: Không tìm thấy TGT cho người dùng này.")
            return None, None
        if rec["tgt"] != tgt:
            error("TGS: TGT không hợp lệ (giả mạo).")
            return None, None
        if datetime.utcnow() > rec["expires"]:
            warn("TGS: TGT đã hết hạn, cần đăng nhập lại.")
            return None, None
        st = "ST-" + service_name + "-" + secrets.token_hex(4)
        exp = datetime.utcnow() + timedelta(seconds=20)
        self.service_tickets[st] = {
            "username": username,
            "service": service_name,
            "expires": exp
        }
        success(f"TGS: Cấp Service Ticket {st} (hết hạn {exp} UTC)")
        return st, exp

# =========================
# LỚP SERVER
# =========================
class Server:
    def __init__(self, name, kdc: KDC):
        self.name = name
        self.kdc = kdc

    def verify_ticket(self, st):
        info(f"{self.name}: Nhận yêu cầu truy cập với ticket {st}")
        time.sleep(0.8)
        rec = self.kdc.service_tickets.get(st)
        if not rec:
            error(f"{self.name}: Ticket không tồn tại hoặc bị giả mạo.")
            return False
        if rec["service"] != self.name:
            error(f"{self.name}: Ticket không cấp cho service này.")
            return False
        if datetime.utcnow() > rec["expires"]:
            warn(f"{self.name}: Ticket hết hạn ({rec['expires']} UTC).")
            return False
        success(f"{self.name}: Ticket hợp lệ. Cho phép user '{rec['username']}' truy cập.")
        return True

# =========================
# CLIENT FLOW
# =========================
def client_flow():
    print(Style.BRIGHT + "\n=== MÔ PHỎNG KERBEROS (CLIENT - KDC - SERVER) ===\n")
    username = input("Nhập username: ").strip()
    password = input("Nhập password: ").strip()

    kdc = KDC()
    server = Server("FileServer", kdc)

    info("[CLIENT] Gửi yêu cầu xác thực tới KDC-AS...")
    tgt, _ = kdc.authenticate(username, password)
    if not tgt:
        return

    info("[CLIENT] Dùng TGT để yêu cầu Service Ticket từ KDC-TGS...")
    st, _ = kdc.issue_service_ticket(username, tgt, server.name)
    if not st:
        return

    info("[CLIENT] Gửi Service Ticket tới FileServer để xác thực truy cập...")
    server.verify_ticket(st)
    print("\n=== KẾT THÚC MÔ PHỎNG ===\n")


# =========================
# MAIN ENTRY
# =========================
if __name__ == "__main__":
    client_flow()
