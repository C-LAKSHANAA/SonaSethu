"""OTP delivery. Real providers in production; console only in development."""

import base64
import json
import logging
import os
import urllib.parse
import urllib.request

from .config import settings

log = logging.getLogger("sonasetu.sms")

MESSAGES = {
    "en-IN": "{code} is your SonaSetu login code. It expires in 10 minutes. Never share it.",
    "hi-IN": "{code} आपका SonaSetu लॉगिन कोड है। यह 10 मिनट में समाप्त होगा। इसे किसी से साझा न करें।",
    "kn-IN": "{code} ನಿಮ್ಮ SonaSetu ಲಾಗಿನ್ ಕೋಡ್. 10 ನಿಮಿಷದಲ್ಲಿ ಅವಧಿ ಮುಗಿಯುತ್ತದೆ. ಯಾರೊಂದಿಗೂ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
}


def send_otp(phone: str, code: str, language: str = "en-IN") -> None:
    text = MESSAGES.get(language, MESSAGES["en-IN"]).format(code=code)
    provider = settings.sms_provider
    if provider == "console":
        log.warning("DEV ONLY: OTP for %s is %s", phone, code)
        return
    if provider == "msg91":
        # MSG91 OTP API (DLT-registered template required in India)
        body = json.dumps({"template_id": os.environ["MSG91_TEMPLATE_ID"], "mobile": phone.lstrip("+"), "otp": code}).encode()
        req = urllib.request.Request(
            "https://control.msg91.com/api/v5/otp",
            data=body,
            headers={"authkey": os.environ["MSG91_AUTH_KEY"], "content-type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=10).read()
        return
    if provider == "twilio":
        sid, token, sender = os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"], os.environ["TWILIO_FROM"]
        data = urllib.parse.urlencode({"To": phone, "From": sender, "Body": text}).encode()
        req = urllib.request.Request(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json", data=data)
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode())
        urllib.request.urlopen(req, timeout=10).read()
        return
    raise RuntimeError(f"Unknown SMS_PROVIDER {provider}")
