import smtplib
from config import Config

server = None

try:
    server = smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=30
    )

    server.ehlo()

    print("Gmail AUTH mechanisms:",
          server.esmtp_features.get("auth", "Not advertised"))

    server.login(
        Config.MAIL_USERNAME,
        Config.MAIL_PASSWORD
    )

    print("SUCCESS: Gmail authentication working")

except smtplib.SMTPAuthenticationError as error:
    print("Authentication rejected. Code:", error.smtp_code)
    print("Response:", error.smtp_error.decode(errors="replace"))

except Exception as error:
    print("Error:", type(error).__name__)
    print("SMTP test unsuccessful.")

finally:
    if server:
        try:
            server.quit()
        except Exception:
            server.close()
