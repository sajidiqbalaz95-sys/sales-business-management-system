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

    def login_response(challenge=None):
        if challenge is None:
            return Config.MAIL_USERNAME
        return Config.MAIL_PASSWORD

    server.auth("LOGIN", login_response)

    print("SUCCESS: Gmail LOGIN authentication working")

except Exception as error:
    print("Result:", type(error).__name__)
    if isinstance(error, smtplib.SMTPAuthenticationError):
        print("SMTP code:", error.smtp_code)
    print("Authentication test unsuccessful.")

finally:
    if server:
        try:
            server.quit()
        except Exception:
            server.close()
