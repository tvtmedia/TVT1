import keyring

SERVICE = "OwlhouseStudio"

def set_secret(account_id, secret):
    if not secret:
        delete_secret(account_id)
        return
    try:
        keyring.set_password(SERVICE, str(account_id), secret)
        if keyring.get_password(SERVICE, str(account_id)) != secret:
            raise RuntimeError("Không xác minh được dữ liệu trong Windows Credential Manager.")
    except Exception as e:
        raise RuntimeError("Không thể lưu API key an toàn bằng Windows Credential Manager. "
                           "Hãy kiểm tra dịch vụ Credential Manager của Windows. Chi tiết: " + str(e))

def get_secret(account_id):
    try:
        return keyring.get_password(SERVICE, str(account_id))
    except Exception:
        return None

def delete_secret(account_id):
    try:
        keyring.delete_password(SERVICE, str(account_id))
    except Exception:
        pass
