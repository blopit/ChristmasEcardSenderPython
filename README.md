# ChristmasEcardSenderPython
Updated christmas ecard sender but for python

## Usage

1. Copy `config.template.py` to `config.py` and fill in the SMTP details for
   `innkeeper@lionmotel.com`. The script refuses to send from any other address.
2. Put the people to send to in `recipients.csv` (`name,email`).
3. Prepare the card and check it — this sends nothing and writes `preview.html`:

   ```bash
   python christmas_ecard_sender.py
   ```

4. Send one test card to yourself:

   ```bash
   python christmas_ecard_sender.py --send --test you@example.com
   ```

5. Send to everyone in `recipients.csv`:

   ```bash
   python christmas_ecard_sender.py --send
   ```

Every address that has been sent a card is recorded in `sent_<year>.txt`.
Running `--send` again skips those addresses, so nobody gets a second card —
if a run fails partway, just run it again to pick up the rest.

## New year, new card

Add the new image to the repo and update `CARD_YEAR`, `CARD_IMAGE` and
`CARD_SUBJECT` at the top of `christmas_ecard_sender.py`.
