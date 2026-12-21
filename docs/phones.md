# Phone numbers and key people

Sellbird keeps two kinds of numbers for the companies it finds.

**From the company's own site (free).** When Scout reads a company's
homepage, team, about and contact pages for people, it also reads every number
printed there: `tel:` links, WhatsApp buttons (`wa.me/...`,
`api.whatsapp.com/send?phone=...`), and numbers in the text. A number printed
without a country code is read as the company's own country (from its
location), and only next to a word like "Tel", "Mobile" or "WhatsApp", so
invoice and order numbers aren't mistaken for phones. This adds no requests:
it uses the pages Scout already fetched.

Each number gets a kind:

| Kind | Means |
|---|---|
| `whatsapp` | A WhatsApp link. In much of the world this is a mobile. |
| `mobile` | A mobile number by its country's numbering plan. |
| `office` | A landline or toll-free number by the numbering plan. |
| `phone` | A number whose plan doesn't say which (US and Canada). |

A number goes to a person when the site prints it next to their name (on
their team card, or "Call Dana on ..."). A number printed on two or more pages
belongs to the business (a header, a footer, a floating WhatsApp button), and
so does one printed next to two people. Every number is kept in the
`phone_numbers` table with its kind, whose it is and the page it was on. A
person's own number is also copied to their record, and the company's office
line becomes the company's number.

**From Hunter, for key people only (uses Hunter searches).** A key person is
someone likely to become a client: they replied with interest, said yes to
your offer, booked a meeting or reached a proposal, or you marked them. Each
cycle Sellbird tags anyone newly warm and asks Hunter's Email Finder for one key
person's number, when they have no mobile or WhatsApp number yet. Each person is
asked about once. The lookup draws on the same monthly Hunter budget as
Sellbird's other Hunter lookups (`HUNTER_MONTHLY_SEARCHES`, 25 by default), and
when Hunter can't be reached Sellbird waits six hours before trying again.
Hunter often has no number for a person: that's expected.

## Commands

```bash
sellbird phones                  # key people and their numbers
sellbird phones --find           # read the sites of companies already on file (free)
sellbird phones --key ID_OR_EMAIL    # mark someone as a key person
sellbird phones --unkey ID_OR_EMAIL  # remove the mark
sellbird phones --hunter         # ask Hunter about key people now, instead of next cycle
```

`sellbird export` includes `phone`, `phone_kind` and `key_person` columns. On
the dashboard a person's number shows its kind, and key people carry a
**Key person** tag with the reason on hover.

## What Sellbird does with a number

Nothing on its own. It never calls anyone. Texting still needs that person's
recorded yes and your approval of each text (see `texting.md`). When you call
someone yourself, follow the calling rules where they are: many countries set
calling hours, require you to say who you are, and expect you to stop when
someone says no.
