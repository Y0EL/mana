"""
Email Tool — kirim surat via SMTP dengan attachment PDF opsional.

Config (wajib ada di .env sebelum dipakai):
  SMTP_HOST  = smtp.gmail.com
  SMTP_PORT  = 587
  SMTP_USER  = youraddress@gmail.com
  SMTP_PASS  = xxxx xxxx xxxx xxxx   # Gmail App Password (bukan password biasa)

Cara mendapat Gmail App Password:
  Google Account → Security → 2-Step Verification → App Passwords → Mail / Other
"""
from __future__ import annotations

import os
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_email(
    to_email: str,
    subject: str,
    body: str,
    pdf_path: str | None = None,
    from_name: str = "PT Gemilang Satria Perkasa",
) -> dict:
    """
    Kirim email ke to_email. Body sebagai plain-text.
    Jika pdf_path disediakan dan file ada, lampirkan sebagai attachment.

    Returns:
        {"success": True, "to": to_email}
        {"success": False, "error": "..."}
    """
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")

    if not smtp_user or not smtp_pass:
        return {
            "success": False,
            "error": "SMTP_USER dan SMTP_PASS belum dikonfigurasi di .env",
        }

    msg            = MIMEMultipart()
    msg["From"]    = f"{from_name} <{smtp_user}>"
    msg["To"]      = to_email
    msg["Subject"] = subject

    # Body teks
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # Attachment PDF
    if pdf_path and os.path.isfile(pdf_path):
        with open(pdf_path, "rb") as f:
            part = MIMEApplication(f.read(), _subtype="pdf")
        fname = os.path.basename(pdf_path)
        part.add_header("Content-Disposition", "attachment", filename=fname)
        msg.attach(part)

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, to_email, msg.as_string())
        return {"success": True, "to": to_email}
    except smtplib.SMTPAuthenticationError:
        return {
            "success": False,
            "error": "Autentikasi SMTP gagal. Pastikan SMTP_PASS adalah App Password, bukan password Gmail biasa.",
        }
    except smtplib.SMTPException as e:
        return {"success": False, "error": f"SMTP error: {str(e)[:200]}"}
    except Exception as e:
        return {"success": False, "error": f"Gagal kirim email: {str(e)[:200]}"}
