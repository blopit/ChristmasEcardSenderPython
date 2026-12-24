import argparse
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from html import escape

# This year's card. Update these three values each year.
CARD_YEAR = 2026
CARD_IMAGE = 'lionmotel_2026.jpeg'
CARD_SUBJECT = "Happy Holidays from the Lion Motel! 🎄"
# The card must always go out from the motel mailbox, never a personal one.
CARD_SENDER = 'innkeeper@lionmotel.com'

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEW_FILE = 'preview.html'
# Addresses that have already been sent this year's card, one per line.
# Kept so that running the script again never sends anyone a second card.
SENT_LOG = os.path.join(BASE_DIR, f'sent_{CARD_YEAR}.txt')


def load_sent():
    if not os.path.exists(SENT_LOG):
        return set()
    with open(SENT_LOG, 'r', encoding='utf-8') as f:
        return {line.strip().lower() for line in f if line.strip()}


def record_sent(email):
    with open(SENT_LOG, 'a', encoding='utf-8') as f:
        f.write(email.strip().lower() + '\n')
        f.flush()
        os.fsync(f.fileno())


def split_pending(recipients):
    """Return (to_send, skipped): drops repeated addresses and anyone already sent."""
    seen = load_sent()
    to_send, skipped = [], []
    for recipient in recipients:
        key = recipient["email"].lower()
        if key in seen:
            skipped.append(recipient)
        else:
            seen.add(key)
            to_send.append(recipient)
    return to_send, skipped


class ChristmasCardSender:
    def __init__(self, sender_email, sender_password, smtp_server, smtp_port):
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port

    def create_html_message(self, recipient_name, image_src='cid:lion_motel_image'):
        html = f"""
        <html>
            <body style="background-color: #f8f8f8; font-family: Arial, sans-serif;">
                <div style="max-width: 600px; margin: 0 auto; padding: 20px; background-color: white; border-radius: 10px; box-shadow: 0 0 10px rgba(0,0,0,0.1);">
                    <h1 style="color: #c41e3a; text-align: center;">Happy Holidays &amp; Happy New Year!</h1>
                    <div style="text-align: center;">
                        <img src="{image_src}" alt="Happy Holidays from JP and Jina at the Lion Motel" style="max-width: 100%; height: auto; border-radius: 8px; margin: 20px 0;">
                    </div>
                    <p style="color: #333; font-size: 16px; line-height: 1.6;">
                        Dear {escape(recipient_name)},
                    </p>
                    <p style="color: #333; font-size: 16px; line-height: 1.6;">
                        Wishing you a wonderful holiday season filled with joy, love, and happiness!
                        May this festive time bring you and your loved ones countless blessings,
                        and may the new year be your best one yet.
                    </p>
                    <p style="color: #333; font-size: 16px; line-height: 1.6; text-align: right;">
                        Best wishes,<br>
                        JP &amp; Jina @ <span style="color: #666;">The Lion Motel</span>
                    </p>
                    <div style="text-align: center; margin-top: 20px; color: #888;">
                        <small>Christmas {CARD_YEAR}</small>
                    </div>
                </div>
            </body>
        </html>
        """
        return html

    def build_message(self, recipient_email, recipient_name):
        msg = MIMEMultipart('related')
        msg['Subject'] = CARD_SUBJECT
        msg['From'] = self.sender_email
        msg['To'] = recipient_email

        html_content = self.create_html_message(recipient_name)
        msg.attach(MIMEText(html_content, 'html'))

        with open(os.path.join(BASE_DIR, CARD_IMAGE), 'rb') as img_file:
            img = MIMEImage(img_file.read())
            img.add_header('Content-ID', '<lion_motel_image>')
            img.add_header('Content-Disposition', 'inline', filename=CARD_IMAGE)
            msg.attach(img)

        return msg

    def send_card(self, recipient_email, recipient_name):
        try:
            msg = self.build_message(recipient_email, recipient_name)

            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.sender_email, self.sender_password)
                server.send_message(msg)

            print(f"Successfully sent Christmas card to {recipient_name} ({recipient_email})")
            return True

        except Exception as e:
            print(f"Failed to send email to {recipient_email}. Error: {str(e)}")
            return False


def preview(recipients):
    """Build every card without connecting to the mail server."""
    card_sender = ChristmasCardSender('preview@example.com', '', '', 0)
    to_send, skipped = split_pending(recipients)

    for recipient in to_send:
        card_sender.build_message(recipient["email"], recipient["name"])
        print(f"Would send to {recipient['name']} ({recipient['email']})")
    for recipient in skipped:
        print(f"Already sent, would skip {recipient['name']} ({recipient['email']})")

    sample_name = recipients[0]["name"] if recipients else "Friend"
    preview_path = os.path.join(BASE_DIR, PREVIEW_FILE)
    with open(preview_path, 'w', encoding='utf-8') as f:
        f.write(card_sender.create_html_message(sample_name, image_src=CARD_IMAGE))

    print(f"\nFrom: {CARD_SENDER}")
    print(f"Subject: {CARD_SUBJECT}")
    print(f"{len(to_send)} card(s) prepared, {len(skipped)} already sent or repeated. Nothing was sent.")
    print(f"Preview written to {preview_path}")


def main():
    parser = argparse.ArgumentParser(description=f"Send the {CARD_YEAR} Lion Motel e-card.")
    parser.add_argument('--send', action='store_true',
                        help="Actually send the cards. Without this, only a preview is prepared.")
    parser.add_argument('--test', metavar='EMAIL',
                        help="With --send, send a single test card to this address instead of the list.")
    args = parser.parse_args()

    from recipients import load_recipients
    recipients = load_recipients(os.path.join(BASE_DIR, 'recipients.csv'))

    if not args.send:
        preview(recipients)
        return

    # Credentials are only needed when really sending
    from config import SMTP_EMAIL, SMTP_PASSWORD, SMTP_SERVER, SMTP_PORT
    if SMTP_EMAIL.strip().lower() != CARD_SENDER:
        raise SystemExit(f"Not sending: config.py is set up for {SMTP_EMAIL}, "
                         f"but the card must be sent from {CARD_SENDER}.")
    card_sender = ChristmasCardSender(SMTP_EMAIL, SMTP_PASSWORD, SMTP_SERVER, SMTP_PORT)

    if args.test:
        # Test cards are not recorded, so the real send still reaches this address
        card_sender.send_card(args.test, "Test")
        return

    to_send, skipped = split_pending(recipients)
    for recipient in skipped:
        print(f"Skipping {recipient['name']} ({recipient['email']}): already sent or repeated")

    sent = 0
    for recipient in to_send:
        if card_sender.send_card(recipient["email"], recipient["name"]):
            record_sent(recipient["email"])
            sent += 1

    print(f"\nSent {sent} of {len(to_send)} card(s); skipped {len(skipped)}.")
    if sent < len(to_send):
        print("Some cards failed. Run again to retry only those; nobody gets a second card.")


if __name__ == "__main__":
    main()
